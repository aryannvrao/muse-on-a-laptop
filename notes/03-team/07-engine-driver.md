# How Intel's driver starts jobs on this chip (25 December, 21:35, read in the open source, nothing measured yet)

Sources: github.com/intel/compute-runtime (9699583) and github.com/intel/llvm (9a593d46), both of 25 December 2026. The installed driver is 32.0.101.9261 and the installed SYCL layer is 2025.2, so both can differ from these sources. The switch names below were found in the installed files.

## What happens today [read]
- SYCL layer: the old "v1" adapter. The new "v2" is the default only from Battlemage on (`common/adapter.cpp`, isBMGorNewer).
- Windows + Arrow Lake: one immediate list per queue (`common/device.cpp`, useImmediateCommandLists). Every job goes to the chip at once.
- The driver's own in-order lists and counting events stay OFF unless `UR_L0_USE_DRIVER_INORDER_LISTS=1` (`queue.cpp:1333`, `platform.cpp:929`).
- So the layer links the jobs itself: every job signals an event of scope "device", the next job waits for it (`event.cpp:1439`, `1593`).
- Driver: this family has `isDcFlushAllowed = true` (`hw_cmds_xe_hpg_core_base.h:87`), and an ordinary event with any scope asks for a cache flush (`event.h:356`, `cmdlist_hw_xehp_and_later.inl:212`). So after EVERY job the chip writes its large cache out to memory and waits.
- The driver's own order between two jobs is lighter: `createBarrierFlags()` only empties the small caches of the cores, not the large one.

## What I expect from it [guess until measured]
- About 1,350 jobs per pass. Measured before: about 5 microseconds for an empty start, 16 with real work around it (plan.md line 54). If the flush is the difference: up to 15 ms of 200 to 214 ms.

## Test, once Muse is closed (no new engine needed, only switches)
| arm | switch |
|---|---|
| today | none |
| driver's order | `UR_L0_USE_DRIVER_INORDER_LISTS=1` |
| new layer | `SYCL_UR_USE_LEVEL_ZERO_V2=1` |
| collected lists | `UR_L0_USE_IMMEDIATE_COMMANDLISTS=0` |

1. `kern/launch.exe` (compiled): 1,350 jobs that wait for each other, three sizes, checks every number.
2. The best arm with the real Muse, in turns with today: time per step, same words, memory (the new layer manages memory differently).
Marks: at least 5 ms less per step in both turns, all numbers right, not more than 0.2 GB more memory. Otherwise dead.

## Other facts about the chip [read]
- 8 threads per unit, units work in fused pairs, matrix unit takes int8, int4 and int2 inputs (`caps_xe_lpg.h`, CapsArlH).
- Relaxed ordering (starting independent jobs in any order) does not exist for this family.
- Direct submission (the program hands jobs to the chip without asking Windows) is supported on Windows for it.

## The larger lead: memory speed
- The chips run at 8533 MT/s on 8 x 16 = 128 bits [read from Windows], so 136.5 GB/s on paper. Muse's weights come in at about 90 [M], 66%.
- Muse's pass is 161 ms of reading. Every 10 GB/s more would save about 16 ms [W].
- To find out: what a plain reading kernel gets at best on this chip (size of a load, loads per thread, order of addresses, 64 KB or 2 MB pages, both groups of keys at once), compared with the weight kernels. The driver places large blocks at 2 MB when little is wasted (`wddm_memory_manager.cpp:100-103`); whether Windows gives whole 2 MB pages behind that is unknown.
