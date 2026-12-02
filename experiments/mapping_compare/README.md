# Mapping Compare

For the two paper reproduction configurations, see [CXLEAK_AE.md](../../CXLEAK_AE.md).

This directory now uses a group-based layout:

- [traces](/home/luyi/research/ramulator2/experiments/mapping_compare/traces)
- [configs](/home/luyi/research/ramulator2/experiments/mapping_compare/configs)
- [stats](/home/luyi/research/ramulator2/experiments/mapping_compare/stats)
- [plots](/home/luyi/research/ramulator2/experiments/mapping_compare/plots)

Address-mapping definitions:

- [address_mappings.md](/home/luyi/research/ramulator2/experiments/mapping_compare/address_mappings.md)

Common DRAM setup used by these experiments:

- `DDR5_32Gb_x4`
- `channel: 2`
- `rank: 1`
- `bankgroup: 2`
- `bank: 8`
- `row: 262144`
- timing preset: `DDR5_3200AN`

Mappings:

- `linear` -> `ChRaBgCoBaRo`
- `interleave` -> `MOP4CLXORRowBits`

## Mixed4

Directories:

- [traces/mixed4](/home/luyi/research/ramulator2/experiments/mapping_compare/traces/mixed4)
- [configs/mixed4](/home/luyi/research/ramulator2/experiments/mapping_compare/configs/mixed4)
- [stats/mixed4](/home/luyi/research/ramulator2/experiments/mapping_compare/stats/mixed4)
- [plots/mixed4](/home/luyi/research/ramulator2/experiments/mapping_compare/plots/mixed4)

Representative plots:

- [performance_linear_vs_interleave_mixed4.pdf](/home/luyi/research/ramulator2/experiments/mapping_compare/plots/mixed4/performance_linear_vs_interleave_mixed4.pdf)
- [performance_linear_vs_interleave_random_mixed4.pdf](/home/luyi/research/ramulator2/experiments/mapping_compare/plots/mixed4/performance_linear_vs_interleave_random_mixed4.pdf)
- [performance_linear_vs_interleave_hybrid50_mixed4.pdf](/home/luyi/research/ramulator2/experiments/mapping_compare/plots/mixed4/performance_linear_vs_interleave_hybrid50_mixed4.pdf)

Included workloads:

- `ls_mixed4_rw80`
- `ls_random_mixed4_rw80`
- `ls_hybrid50_mixed4_rw80`
- `simpleo3_mixed4_rw80`
- `simpleo3_random_mixed4_rw80`
- `simpleo3_hybrid50_mixed4_rw80`

## Page Migration

Directories:

- [traces/page_migration](/home/luyi/research/ramulator2/experiments/mapping_compare/traces/page_migration)
- [configs/page_migration](/home/luyi/research/ramulator2/experiments/mapping_compare/configs/page_migration)
- [stats/page_migration](/home/luyi/research/ramulator2/experiments/mapping_compare/stats/page_migration)
- [plots/page_migration](/home/luyi/research/ramulator2/experiments/mapping_compare/plots/page_migration)

Current focus:

- batch-size sweep for `4KB` page migration
- batch sizes: `1, 2, 4, 8, 16, 32, 64`

Representative outputs:

- [sweep_page_migration_batch.pdf](/home/luyi/research/ramulator2/experiments/mapping_compare/plots/page_migration/sweep_page_migration_batch.pdf)
- [performance_page_migration_supporting_345.pdf](/home/luyi/research/ramulator2/experiments/mapping_compare/plots/page_migration/performance_page_migration_supporting_345.pdf)
- [summary_supporting_345.csv](/home/luyi/research/ramulator2/experiments/mapping_compare/stats/page_migration/summary_supporting_345.csv)
- [summary_supporting_345.md](/home/luyi/research/ramulator2/experiments/mapping_compare/stats/page_migration/summary_supporting_345.md)

Example heatmaps:

- [heatmap_ls_page_migration_4k_batch1_linear.pdf](/home/luyi/research/ramulator2/experiments/mapping_compare/plots/page_migration/heatmap_ls_page_migration_4k_batch1_linear.pdf)
- [heatmap_ls_page_migration_4k_batch1_interleave.pdf](/home/luyi/research/ramulator2/experiments/mapping_compare/plots/page_migration/heatmap_ls_page_migration_4k_batch1_interleave.pdf)
- [heatmap_ls_page_migration_4k_batch8_linear.pdf](/home/luyi/research/ramulator2/experiments/mapping_compare/plots/page_migration/heatmap_ls_page_migration_4k_batch8_linear.pdf)
- [heatmap_ls_page_migration_4k_batch8_interleave.pdf](/home/luyi/research/ramulator2/experiments/mapping_compare/plots/page_migration/heatmap_ls_page_migration_4k_batch8_interleave.pdf)

## Page Promotion

Directories:

- [traces/page_promotion](/home/luyi/research/ramulator2/experiments/mapping_compare/traces/page_promotion)
- [configs/page_promotion](/home/luyi/research/ramulator2/experiments/mapping_compare/configs/page_promotion)
- [stats/page_promotion](/home/luyi/research/ramulator2/experiments/mapping_compare/stats/page_promotion)
- [plots/page_promotion](/home/luyi/research/ramulator2/experiments/mapping_compare/plots/page_promotion)

Available promotion concurrency patterns:

- `page_concurrency_*`
  line-by-line round-robin across active pages
- `page_chunk8_concurrency_*`
  chunked round-robin, `8` cache lines per page before switching
- `page_serial_concurrency_*`
  one page at a time, then switch pages

Sweep plots:

- [sweep_page_concurrency.pdf](/home/luyi/research/ramulator2/experiments/mapping_compare/plots/page_promotion/sweep_page_concurrency.pdf)
- [sweep_page_chunk8_concurrency.pdf](/home/luyi/research/ramulator2/experiments/mapping_compare/plots/page_promotion/sweep_page_chunk8_concurrency.pdf)
- [sweep_page_serial_concurrency.pdf](/home/luyi/research/ramulator2/experiments/mapping_compare/plots/page_promotion/sweep_page_serial_concurrency.pdf)

Summary tables:

- [summary.csv](/home/luyi/research/ramulator2/experiments/mapping_compare/stats/page_promotion/summary.csv)
- [summary_chunk8.csv](/home/luyi/research/ramulator2/experiments/mapping_compare/stats/page_promotion/summary_chunk8.csv)
- [summary_serial.csv](/home/luyi/research/ramulator2/experiments/mapping_compare/stats/page_promotion/summary_serial.csv)

## Aggregate

Directories:

- [traces/aggregate](/home/luyi/research/ramulator2/experiments/mapping_compare/traces/aggregate)
- [configs/aggregate](/home/luyi/research/ramulator2/experiments/mapping_compare/configs/aggregate)
- [stats/aggregate](/home/luyi/research/ramulator2/experiments/mapping_compare/stats/aggregate)
- [plots/aggregate](/home/luyi/research/ramulator2/experiments/mapping_compare/plots/aggregate)

Current aggregate trace:

- `ls_2host_pagemig8_mixed4`
  - host A: page migration batch-8
  - host B: mixed4 `rw80`
  - fixed interleave: `16` requests from A, then `16` from B

Outputs:

- [performance_linear_vs_interleave_2host_pagemig8_mixed4.pdf](/home/luyi/research/ramulator2/experiments/mapping_compare/plots/aggregate/performance_linear_vs_interleave_2host_pagemig8_mixed4.pdf)
- [heatmap_ls_2host_pagemig8_mixed4_linear.pdf](/home/luyi/research/ramulator2/experiments/mapping_compare/plots/aggregate/heatmap_ls_2host_pagemig8_mixed4_linear.pdf)
- [heatmap_ls_2host_pagemig8_mixed4_interleave.pdf](/home/luyi/research/ramulator2/experiments/mapping_compare/plots/aggregate/heatmap_ls_2host_pagemig8_mixed4_interleave.pdf)

## Notes

- `plots/summary_pdf` still contains a few older PDFs that have not been regrouped.
- The grouped directories above are the current source of truth.
