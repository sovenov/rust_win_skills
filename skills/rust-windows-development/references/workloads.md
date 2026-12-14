# Large data and idle power

First fix a repeatable workload and a correctness oracle. Use sanitized datasets with duplicates, Unicode, skew, long paths and a failed read at the end. Test an empty store, ordinary size and the largest supported size. Record process bitness. On x86 measure private bytes and contiguous allocation failures before choosing a batch size.

## A million records in a small window

- Keep stable row IDs. Request a page by sort key plus unique ID. Use an index matching that order and a fixed snapshot for a multi-page operation. Test ties, updates and deletions at page boundaries. Sorting only the current page produces a false global order.
- Use a virtual list or grid. For [LVS_OWNERDATA](https://learn.microsoft.com/en-us/windows/win32/controls/list-view-controls-overview) set the item count, serve LVN_GETDISPINFO from memory, and treat cache hints as speculative. Supply a placeholder immediately on a miss. Bound visible data, prefetch and outstanding I/O separately. Verify selection by ID after sort, filter and cache eviction.
- Stream parsing across arbitrary chunk boundaries. Carry incomplete UTF-8 and records including a trailing CR across chunks. Limit record size, pending bytes and queue length. A bounded number of unbounded strings is still unbounded memory. Apply backpressure to workers. Version requests and discard stale results.
- Use one coalesced wake-up for queued results. Drain within a measured time budget, schedule another wake-up if needed, and handle a failed post without losing the pending flag. Never synchronously join a sender blocked on a full channel from the UI thread.

## Battery and throughput

Compare idle, minimized, visible idle, scrolling while indexing, cancellation and resume. Keep the artifact, machine, resolution, display refresh, power source and power plan fixed within each pair. Compare time to first result, p95 input delay, throughput, peak private bytes, idle CPU and wake-ups. Use [process samples](performance.md) for resource trends. For energy claims collect a power trace or meter reading on the same hardware over equal work. CPU percent alone cannot establish battery life.

Block on events when idle. Stop unnecessary timers and frame requests while hidden. Coalesce progress and disk writes, invalidate only dirty regions and bound background concurrency. Avoid system-wide timer or power-plan changes. Request [sleep prevention](https://learn.microsoft.com/en-us/windows/win32/api/winbase/nf-winbase-setthreadexecutionstate) only for explicit tasks that need it and release on completion, error and cancellation. Check unplug, sleep, resume, device loss and close mid-task.
