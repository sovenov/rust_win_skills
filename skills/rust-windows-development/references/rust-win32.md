# Rust at a Win32 boundary

## Pick an ownership model before writing the callback

Keep the domain state testable without a live HWND. Translate UI events into actions, compute the change, then apply effects after releasing the mutable borrow. Windows can synchronously call back into the same thread during [SendMessage](https://learn.microsoft.com/en-us/windows/win32/api/winuser/nf-winuser-sendmessagew), focus, layout, destruction or immediate painting. A mutex on that thread can deadlock, a nested RefCell borrow can panic and aliasing a live `&mut` through a raw pointer can be undefined behavior.

```rust
// End the mutable borrow before any effect can re-enter the window procedure.
let effects = {
    let mut model = state.borrow_mut();
    model.reduce(event) // Return owned effects. Keep Windows calls outside reduce.
};
for effect in effects {
    dispatch(effect); // Revalidate the target if previous effects can destroy it.
}
```

- Use the project's existing projection ([windows or windows-sys](https://github.com/microsoft/windows-rs)). Verify signatures and feature gates for its locked version. Use `extern "system"` for Win32 callbacks, pointer-sized message types and the exact documented result. Keep unsafe blocks small and document validity, lifetime, thread and cleanup. Never allow [unwinding across an incompatible ABI](https://doc.rust-lang.org/nomicon/ffi.html#ffi-and-unwinding). Avoid panic paths in callbacks, including formatting or indexing unchecked foreign input. Catching an unwind cannot repair partially mutated state or an aborting panic.
- If using `GWLP_USERDATA`, plan for messages before association, failure during creation, re-entry and destruction. Check the documented last-error convention for an ambiguous zero return. Pass a borrowed model only if its storage outlives the entire window and callback stack. For owned state, define which side reclaims it on *each* creation path. Detach at `WM_NCDESTROY` and release once the last active callback is done. Never reconstruct a Box for each message.
- On a worker, own any input that crosses threads. Deliver a bounded queue of owned results via a wakeup message, coalesce redundant work and discard stale generations. Handle PostMessage failure, disconnection, closing a window mid-task and cancellation. A queued raw pointer can leak when its target goes away. Avoid joining a worker that is waiting for the UI thread.
- Preserve Windows paths as `Path` or `OsStr`. Use wide APIs and explicit NUL termination when required. Reject embedded NUL before a NUL-terminated call. Keep buffers and any referenced structures live until the API is done. Capture `last_os_error` immediately only for calls that define it. Preserve HRESULT and context for COM errors. Balance COM initialization on the owning thread, including successful S_FALSE. Respect apartment boundaries.

## Review a message loop

For [GetMessageW](https://learn.microsoft.com/en-us/windows/win32/api/winuser/nf-winuser-getmessagew), handle −1 as an error and 0 as quit. Only translate or dispatch a retrieved message. Respect the framework's event loop if there is one. Match `WM_COMMAND` by source and command ID. A control notification includes an HWND. An accelerator carries 1 in the high word of `wParam`. Avoid dispatching a message twice after successful translation. Keep a diagnostic path for initialization and pump failures in a GUI-subsystem executable.

## Review release pairs

| Acquisition | End of ownership |
| --- | --- |
| Owned file or event handle | CloseHandle, respecting that API's specific failure sentinel |
| FindFirstFile | FindClose |
| GetDC | ReleaseDC on the same thread |
| BeginPaint | EndPaint, including early exits |
| CreateCompatibleDC | DeleteDC |
| Created pens, fonts, bitmaps, brushes | Restore selected objects, then DeleteObject |
| Stock brush, shared icon, borrowed HWND, GetModuleHandle | Do not free borrowed resources |
| Owned LoadLibrary reference | FreeLibrary only after calls and borrowed pointers are finished |

Prefer typed owners (e.g. `OwnedHandle` where CloseHandle is correct). Test the error path after each acquisition, repeated open/close, resize while work completes and destruction with a queued result. Use an integration test for message order and a deterministic unit test for stale result rejection.

Cross-check the exact [window procedure contract](https://learn.microsoft.com/en-us/windows/win32/winmsg/about-window-procedures) and [Rust Windows I/O ownership types](https://doc.rust-lang.org/std/os/windows/io/index.html).
