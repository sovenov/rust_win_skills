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

## Prove the unsafe boundary

For new examples and changed FFI paths enforce `unsafe_op_in_unsafe_fn`, `clippy::undocumented_unsafe_blocks` and `clippy::missing_safety_doc`. Each unsafe block or impl needs an adjacent `// SAFETY:` explaining the actual invariants. State who owns the allocation or handle, its bounds and lifetime, permissible threads, what can re-enter and who releases it. Group only operations that share those facts. Document every public unsafe function with a `# Safety` section specifying caller obligations. If callers can violate an invariant through safe code, narrow the interface or make those preconditions explicit in an unsafe API. A comment cannot make an invalid call correct.

Prefer a safe library abstraction when it covers the requirement. For an owned raw handle check **that function's** failure value before constructing a wrapper. Transfer ownership only once. This example requires windows-sys Win32_Foundation, Win32_Security and Win32_System_Threading.

```rust
use std::{io, os::windows::io::{FromRawHandle, OwnedHandle}, ptr::null};
use windows_sys::Win32::System::Threading::CreateEventW;

fn new_signal() -> io::Result<OwnedHandle> {
    // SAFETY: Default security, unnamed auto-reset event. Both optional pointers
    // are null. No pointer or callback escapes this call.
    let event = unsafe { CreateEventW(null(), 0, 0, null()) };
    if event.is_null() {
        return Err(io::Error::last_os_error());
    }
    // SAFETY: A successful CreateEventW returns one owned CloseHandle handle.
    // This is the only transfer. No manual close occurs after this point.
    Ok(unsafe { OwnedHandle::from_raw_handle(event) })
}
```

- CreateFileW signals failure with INVALID_HANDLE_VALUE. LoadIconW returns NULL on failure and a shared icon on success. Capture a documented [last error](https://learn.microsoft.com/en-us/windows/win32/api/errhandlingapi/nf-errhandlingapi-getlasterror) immediately, before formatting, cleanup or another API call. InitCommonControlsEx documents only BOOL. Return an operation-specific error there. For HRESULT use its success convention and retain the original code.
- For ambiguous GetWindowLongPtrW/SetWindowLongPtrW zero, clear the last error immediately before the call and check it immediately after a zero result. Never use stale thread state as evidence. Keep the original error when cleanup also fails.
- For file operations return the operation, error code and safe path context with the captured error. Show an actionable message for missing and denied files. Preserve edits on open, decode and late read failures. Keep sensitive paths out of telemetry.
- In callback and production input paths use explicit Result handling. Surface failure once, keep the previous document, restore control state and allow retry. Avoid unwrap, expect, direct indexing of foreign values and panics crossing the window procedure. Allow justified test assertions. On existing projects scope lint changes to the requested work. Review exceptions individually.
- Test a failure immediately after allocation, a callback during shutdown, double close attempts, invalid Unicode boundaries and cancellation with a queue full. Verify no stale updates or handle growth. For pure Rust state transitions add deterministic tests independent of the Windows message pump.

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
