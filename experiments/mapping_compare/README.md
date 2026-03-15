# Mapping Compare

This directory currently keeps only two experiments:

- `mixed4_rw80`
- `random_mixed4_rw80`
- `hybrid50_mixed4_rw80`
- `page_migration_4k_batched`

Address-mapping definitions are documented in:

- [address_mappings.md](/home/luyi/research/ramulator2/experiments/mapping_compare/address_mappings.md)

## Common Setup

Both experiments use the same DRAM organization:

- `DDR5_32Gb_x4`
- `channel: 2`
- `rank: 1`
- `bankgroup: 2`
- `bank: 8`
- `row: 262144`
- timing preset: `DDR5_3200AN`

Both experiments compare:

- `linear` -> `ChRaBgCoBaRo`
- `interleave` -> `MOP4CLXORRowBits`

## Mixed4 RW80

Files:

- trace: [ls_mixed4_rw80_1M.trace](/home/luyi/research/ramulator2/experiments/mapping_compare/traces/ls_mixed4_rw80_1M.trace)
- configs:
  - [ddr5_ls_mixed4_rw80_linear.yaml](/home/luyi/research/ramulator2/experiments/mapping_compare/configs/ddr5_ls_mixed4_rw80_linear.yaml)
  - [ddr5_ls_mixed4_rw80_interleave.yaml](/home/luyi/research/ramulator2/experiments/mapping_compare/configs/ddr5_ls_mixed4_rw80_interleave.yaml)
- stats:
  - [ls_mixed4_rw80_linear.stats](/home/luyi/research/ramulator2/experiments/mapping_compare/stats/ls_mixed4_rw80_linear.stats)
  - [ls_mixed4_rw80_interleave.stats](/home/luyi/research/ramulator2/experiments/mapping_compare/stats/ls_mixed4_rw80_interleave.stats)
- plots:
  - [ls_mixed4_rw80_linear_bank_heatmap_percent.pdf](/home/luyi/research/ramulator2/experiments/mapping_compare/plots/bank_heatmaps_pdf/ls_mixed4_rw80_linear_bank_heatmap_percent.pdf)
  - [ls_mixed4_rw80_interleave_bank_heatmap_percent.pdf](/home/luyi/research/ramulator2/experiments/mapping_compare/plots/bank_heatmaps_pdf/ls_mixed4_rw80_interleave_bank_heatmap_percent.pdf)
  - [linear_vs_interleave_mixed4_single_panel.pdf](/home/luyi/research/ramulator2/experiments/mapping_compare/plots/summary_pdf/linear_vs_interleave_mixed4_single_panel.pdf)

Trace pattern:

- `1,000,000` requests total
- `64B / 128B / 256B / 4096B = 60% / 20% / 10% / 10%`
- global `read/write = 80% / 20%`
- each stride uses a separate address region

## Random Mixed4 RW80

Files:

- trace: [ls_random_mixed4_rw80_1M.trace](/home/luyi/research/ramulator2/experiments/mapping_compare/traces/ls_random_mixed4_rw80_1M.trace)
- configs:
  - [ddr5_ls_random_mixed4_rw80_linear.yaml](/home/luyi/research/ramulator2/experiments/mapping_compare/configs/ddr5_ls_random_mixed4_rw80_linear.yaml)
  - [ddr5_ls_random_mixed4_rw80_interleave.yaml](/home/luyi/research/ramulator2/experiments/mapping_compare/configs/ddr5_ls_random_mixed4_rw80_interleave.yaml)
- stats:
  - [ls_random_mixed4_rw80_linear.stats](/home/luyi/research/ramulator2/experiments/mapping_compare/stats/ls_random_mixed4_rw80_linear.stats)
  - [ls_random_mixed4_rw80_interleave.stats](/home/luyi/research/ramulator2/experiments/mapping_compare/stats/ls_random_mixed4_rw80_interleave.stats)
- plots:
  - [ls_random_mixed4_rw80_linear_bank_heatmap_percent.pdf](/home/luyi/research/ramulator2/experiments/mapping_compare/plots/bank_heatmaps_pdf/ls_random_mixed4_rw80_linear_bank_heatmap_percent.pdf)
  - [ls_random_mixed4_rw80_interleave_bank_heatmap_percent.pdf](/home/luyi/research/ramulator2/experiments/mapping_compare/plots/bank_heatmaps_pdf/ls_random_mixed4_rw80_interleave_bank_heatmap_percent.pdf)
  - [linear_vs_interleave_random_mixed4_single_panel_mpl.pdf](/home/luyi/research/ramulator2/experiments/mapping_compare/plots/summary_pdf/linear_vs_interleave_random_mixed4_single_panel_mpl.pdf)

Trace pattern:

- `1,000,000` requests total
- same stride mix as `mixed4_rw80`: `64B / 128B / 256B / 4096B = 60% / 20% / 10% / 10%`
- same global `read/write = 80% / 20%`
- each stride uses a separate address region
- unlike `mixed4_rw80`, the next stride stream is chosen from a fixed random shuffle with a deterministic seed

## Hybrid50 Mixed4 RW80

Files:

- trace: [ls_hybrid50_mixed4_rw80_1M.trace](/home/luyi/research/ramulator2/experiments/mapping_compare/traces/ls_hybrid50_mixed4_rw80_1M.trace)
- configs:
  - [ddr5_ls_hybrid50_mixed4_rw80_linear.yaml](/home/luyi/research/ramulator2/experiments/mapping_compare/configs/ddr5_ls_hybrid50_mixed4_rw80_linear.yaml)
  - [ddr5_ls_hybrid50_mixed4_rw80_interleave.yaml](/home/luyi/research/ramulator2/experiments/mapping_compare/configs/ddr5_ls_hybrid50_mixed4_rw80_interleave.yaml)
- stats:
  - [ls_hybrid50_mixed4_rw80_linear.stats](/home/luyi/research/ramulator2/experiments/mapping_compare/stats/ls_hybrid50_mixed4_rw80_linear.stats)
  - [ls_hybrid50_mixed4_rw80_interleave.stats](/home/luyi/research/ramulator2/experiments/mapping_compare/stats/ls_hybrid50_mixed4_rw80_interleave.stats)
- plots:
  - [ls_hybrid50_mixed4_rw80_linear_bank_heatmap_percent.pdf](/home/luyi/research/ramulator2/experiments/mapping_compare/plots/bank_heatmaps_pdf/ls_hybrid50_mixed4_rw80_linear_bank_heatmap_percent.pdf)
  - [ls_hybrid50_mixed4_rw80_interleave_bank_heatmap_percent.pdf](/home/luyi/research/ramulator2/experiments/mapping_compare/plots/bank_heatmaps_pdf/ls_hybrid50_mixed4_rw80_interleave_bank_heatmap_percent.pdf)
  - [linear_vs_interleave_hybrid50_mixed4_single_panel_mpl.pdf](/home/luyi/research/ramulator2/experiments/mapping_compare/plots/summary_pdf/linear_vs_interleave_hybrid50_mixed4_single_panel_mpl.pdf)

Trace pattern:

- `1,000,000` requests total
- same stride mix as `mixed4_rw80`: `64B / 128B / 256B / 4096B = 60% / 20% / 10% / 10%`
- same global `read/write = 80% / 20%`
- `50%` of accesses follow the deterministic stream order from `mixed4_rw80`
- `50%` of accesses follow the deterministic random order from `random_mixed4_rw80`

## Page Migration 4KB Batched

Files:

- trace: [ls_page_migration_4k_batched.trace](/home/luyi/research/ramulator2/experiments/mapping_compare/traces/ls_page_migration_4k_batched.trace)
- configs:
  - [ddr5_ls_page_migration_4k_batched_linear.yaml](/home/luyi/research/ramulator2/experiments/mapping_compare/configs/ddr5_ls_page_migration_4k_batched_linear.yaml)
  - [ddr5_ls_page_migration_4k_batched_interleave.yaml](/home/luyi/research/ramulator2/experiments/mapping_compare/configs/ddr5_ls_page_migration_4k_batched_interleave.yaml)
- stats:
  - [ls_page_migration_4k_batched_linear.stats](/home/luyi/research/ramulator2/experiments/mapping_compare/stats/ls_page_migration_4k_batched_linear.stats)
  - [ls_page_migration_4k_batched_interleave.stats](/home/luyi/research/ramulator2/experiments/mapping_compare/stats/ls_page_migration_4k_batched_interleave.stats)
- plots:
  - [ls_page_migration_4k_batched_linear_bank_heatmap_percent.pdf](/home/luyi/research/ramulator2/experiments/mapping_compare/plots/bank_heatmaps_pdf/ls_page_migration_4k_batched_linear_bank_heatmap_percent.pdf)
  - [ls_page_migration_4k_batched_interleave_bank_heatmap_percent.pdf](/home/luyi/research/ramulator2/experiments/mapping_compare/plots/bank_heatmaps_pdf/ls_page_migration_4k_batched_interleave_bank_heatmap_percent.pdf)
  - [linear_vs_interleave_page_migration_4k_batched_single_panel.pdf](/home/luyi/research/ramulator2/experiments/mapping_compare/plots/summary_pdf/linear_vs_interleave_page_migration_4k_batched_single_panel.pdf)

Trace pattern:

- repeated migration of the same `4KB` page
- `old page = 0x80000000`
- `new page = 0x10000000`
- one batch moves `8` cache lines
- batch pattern:

```text
LD old + 0 ... old + 448
ST new + 0 ... new + 448
```

- then the next `8` cache lines are migrated
- the whole page migration is repeated for many rounds to stabilize the stats
