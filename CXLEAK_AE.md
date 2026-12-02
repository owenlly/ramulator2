# CXLeak artifact evaluation configurations

This branch preserves the custom linear and XOR mappers used for CXLeak's
back-end DRAM simulations. The two paper results were collected with different
DRAM organizations and mapping versions. Use the matching configuration pair:

| Workload | Configuration stem under experiments/mapping_compare/configs | Bank groups / banks per group | XOR channel row bit |
|---|---|---|---|
| Mixed stream/random | mixed4/ddr5_ls_hybrid50_mixed4_rw80 | 1 / 16 | 22 (default) |
| 4 KiB page migration, batch 8 | page_migration/ddr5_ls_page_migration_4k_batch8 | 2 / 8 | 21 (explicit) |

Each stem has `_linear.yaml` and `_interleave.yaml`. They reference the checked-in
traces. Both workloads use two channels, one rank, DDR5_3200AN, FRFCFS, and an
open-row policy. The mixed trace has 1,000,000 requests (80% reads); page migration
has 1,280,000 requests (50% reads).

The current local mapper changes are retained. `channel_row_bit: 21` additionally
selects the archived XOR mapping for the page-migration result. The linear
mapper uses the original generic layout for that archived 2-bank-group setup.
With 1 bank group and 16 banks it uses the newer explicit PA-bit layout.

Rebuilding and replaying these four configurations matches the original cycle
counts, row-event counts, and latency sums. Using the original plotting formula,
XOR reduces read latency by 8.026% and raises bandwidth by 32.038% for the mixed
trace; the page-migration changes are 3.915% and 15.086%, respectively.
These are two recorded model configurations, not a controlled comparison between
the workloads under an identical DRAM organization.

The original simulation stopping rule and metric calculation are preserved.
The trace frontend stops after the final request is accepted, without draining
all outstanding requests. The original plotting script divides latency sums by
read row-event counts; controller enqueue-attempt counters are not used.

Build from the repository root with CMake and a C++20 compiler:

```sh
cmake -S . -B build -DCMAKE_BUILD_TYPE=Release
cmake --build build --parallel 4
```

Run a configuration with `build/ramulator2 -f PATH_TO_YAML` from this directory.
Capture stdout to obtain the raw statistics. The AE's run.py provides timestamped
outputs, validation, and plotting. The three CMake dependency revisions are
pinned; all dependency sources and binaries stay in the build directory.
