# Cache Simulator

A Python-based trace-driven simulator for evaluating a split Instruction Cache (I‑Cache) and Data Cache (D‑Cache), with support for prefetching and unaligned‐access penalties.

## Introduction
This simulator models two independent caches (I‑Cache and D‑Cache) and measures how prefetching and misaligned data accesses affect performance.

## Cache Implementation Details

- **Cache Structure**  
  Two separate caches (I‑Cache and D‑Cache), each with configurable:
  - Total size
  - Block size
  - Associativity
  - Replacement policy (LRU, FIFO, Random)

- **Prefetching Scheme**  
  On every I‑Cache demand miss, the next `N` sequential blocks are prefetched into the I‑Cache (where `N` = `--prefetch-depth`).

- **Access Penalties**  
  In the D‑Cache, any data access crossing a block boundary (unaligned access) incurs a configurable penalty (`--penalty-cycles`).

## Configurable Parameters

| Parameter           | I‑Cache Default | D‑Cache Default | CLI Flag                       |
|---------------------|-----------------|-----------------|--------------------------------|
| **Total Size**      | 32 KB           | 32 KB           | `--i-total-size`, `--d-total-size`   |
| **Block Size**      | 64 B            | 64 B            | `--i-block-size`, `--d-block-size`   |
| **Associativity**   | 4‑way           | 4‑way           | `--i-associativity`, `--d-associativity` |
| **Replacement Policy** | LRU           | LRU             | `--policy`                     |
| **Prefetch Depth**  | 2 blocks        | N/A             | `--prefetch-depth`             |
| **Unaligned Penalty** | N/A           | 2 cycles        | `--penalty-cycles`             |

## Performance Metrics Tracked
- **Hits/Misses** for both I‑Cache and D‑Cache  
- **Miss Rates**  
- **I‑Cache**: Prefetches issued & prefetch hits  
- **D‑Cache**: Unaligned‐access count & total penalty cycles  

## Observations
- **Prefetching** reduces I‑cache miss rate on sequential code, but too large a depth can pollute the cache.  
- **Unaligned Access Penalty**: Frequent misaligned data accesses incur significant cycle penalties.  
- **Associativity**: Increasing associativity lowers miss rates up to a point of diminishing returns.  
- **Replacement Policy**: LRU generally outperforms FIFO or Random on predictable access patterns.

## Output Storage
All collected inputs and performance metrics are saved to a CSV file named `results.csv`. Each run appends one row (with headers on first run), making it easy to compare configurations side by side.

## Conclusion
This simulator clearly demonstrates how prefetching and alignment penalties impact cache performance. By tuning cache size, block size, associativity, and other parameters, you can optimize for different workloads and find the best balance between hit rate and complexity.
