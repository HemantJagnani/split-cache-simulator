import csv
import argparse
import os
import random

# Define the interface for eviction policies
class ReplacementPolicy:
    def on_hit(self, set_list, tag):
        # Called on a cache hit; default does nothing
        pass

    def on_insert(self, set_list, tag):
        # Called when inserting a new block; default does nothing
        pass

    def choose_victim(self, set_list):
        # Choose which block to evict when the set is full
        raise NotImplementedError


# Least Recently Used (LRU) policy
class LRU(ReplacementPolicy):
    def on_hit(self, set_list, tag):
        # Move accessed tag to MRU position
        set_list.remove(tag)
        set_list.append(tag)

    def on_insert(self, set_list, tag):
        # Insert new tag at MRU position
        set_list.append(tag)

    def choose_victim(self, set_list):
        # Evict the LRU block at index 0
        return 0


# First-In, First-Out (FIFO) policy
class FIFO(ReplacementPolicy):
    def on_hit(self, set_list, tag):
        # Do not reorder on hit
        pass

    def on_insert(self, set_list, tag):
        # Enqueue new tag at the end
        set_list.append(tag)

    def choose_victim(self, set_list):
        # Evict the oldest block at index 0
        return 0


# Random eviction policy
class RandomPolicy(ReplacementPolicy):
    def on_hit(self, set_list, tag):
        # No reordering on hit
        pass

    def on_insert(self, set_list, tag):
        # Add new tag to the set
        set_list.append(tag)

    def choose_victim(self, set_list):
        # Evict a random block
        return random.randrange(len(set_list))


# Generic cache structure
class Cache:
    def __init__(self, total_size, block_size, associativity, policy):
        # Initialize cache parameters and data structures
        self.block_size = block_size
        self.num_sets = (total_size // block_size) // associativity
        self.assoc = associativity
        self.policy = policy
        self.sets = [[] for _ in range(self.num_sets)]
        # Counters for hits, misses, and prefetch hits
        self.hits = 0
        self.misses = 0
        self.prefetch_hits = 0

    def _get_indices(self, addr):
        # Compute set index and tag from the address
        block_addr = addr // self.block_size
        set_idx = block_addr % self.num_sets
        tag = block_addr // self.num_sets
        return set_idx, tag

    def access_block(self, addr, is_prefetch=False):
        # Access a block, update counters, and apply eviction policy as needed
        set_idx, tag = self._get_indices(addr)
        sl = self.sets[set_idx]

        if tag in sl:
            # Cache hit
            if is_prefetch:
                self.prefetch_hits += 1
            else:
                self.hits += 1
            self.policy.on_hit(sl, tag)
        else:
            # Cache miss
            if not is_prefetch:
                self.misses += 1
            # Evict if set is full
            if len(sl) >= self.assoc:
                victim_idx = self.policy.choose_victim(sl)
                sl.pop(victim_idx)
            # Insert new tag
            self.policy.on_insert(sl, tag)


# Instruction cache with prefetching
class ICache(Cache):
    def __init__(self, total_size, block_size, associativity,
                 prefetch_depth=2, policy=None):
        # Default to LRU if no policy given
        if policy is None:
            policy = LRU()
        super().__init__(total_size, block_size, associativity, policy)
        self.prefetch_depth = prefetch_depth
        self.prefetch_count = 0

    def fetch(self, addr):
        # Perform demand fetch
        prev_misses = self.misses
        self.access_block(addr, is_prefetch=False)

        # If it was a miss, prefetch next blocks
        if self.misses > prev_misses:
            base_block = (addr // self.block_size) * self.block_size
            for k in range(1, self.prefetch_depth + 1):
                prefetch_addr = base_block + k * self.block_size
                self.access_block(prefetch_addr, is_prefetch=True)
                self.prefetch_count += 1


# Data cache with unaligned access penalty
class DCache(Cache):
    def __init__(self, total_size, block_size, associativity,
                 penalty_cycles=2, policy=None):
        # Default to LRU if no policy given
        if policy is None:
            policy = LRU()
        super().__init__(total_size, block_size, associativity, policy)
        self.penalty_cycles = penalty_cycles
        self.unaligned_count = 0
        self.total_penalty = 0

    def access(self, addr, size):
        # Check for unaligned access across block boundary
        offset = addr % self.block_size
        if offset + size > self.block_size:
            self.unaligned_count += 1
            self.total_penalty += self.penalty_cycles
        # Always a demand fetch
        self.access_block(addr, is_prefetch=False)


def main():
    # Parse command-line arguments
    parser = argparse.ArgumentParser("Trace-driven cache simulator")
    parser.add_argument("trace_file", help="Path to your trace file")
    # I-Cache parameters
    parser.add_argument("--i-total-size",    type=int, default=32*1024,
                        help="I-Cache total size in bytes")
    parser.add_argument("--i-block-size",    type=int, default=64,
                        help="I-Cache block size in bytes")
    parser.add_argument("--i-associativity", type=int, default=4,
                        help="I-Cache associativity (ways)")
    parser.add_argument("--prefetch-depth",  type=int, default=2,
                        help="I-Cache prefetch depth")
    # D-Cache parameters
    parser.add_argument("--d-total-size",    type=int, default=32*1024,
                        help="D-Cache total size in bytes")
    parser.add_argument("--d-block-size",    type=int, default=64,
                        help="D-Cache block size in bytes")
    parser.add_argument("--d-associativity", type=int, default=4,
                        help="D-Cache associativity (ways)")
    parser.add_argument("--penalty-cycles",  type=int, default=2,
                        help="Unaligned access penalty cycles")
    # Shared replacement policy
    parser.add_argument("--policy",
                        choices=["LRU","FIFO","Random"],
                        default="LRU",
                        help="Replacement policy for both caches")
    args = parser.parse_args()

    # Configure I-Cache and D-Cache separately
    policy_cls = {"LRU": LRU, "FIFO": FIFO, "Random": RandomPolicy}[args.policy]
    icache = ICache(
        total_size=args.i_total_size,
        block_size=args.i_block_size,
        associativity=args.i_associativity,
        prefetch_depth=args.prefetch_depth,
        policy=policy_cls()
    )
    dcache = DCache(
        total_size=args.d_total_size,
        block_size=args.d_block_size,
        associativity=args.d_associativity,
        penalty_cycles=args.penalty_cycles,
        policy=policy_cls()
    )

    # Process each trace line
    with open(args.trace_file, 'r', encoding='utf-8', errors='ignore') as f:
        for line in f:
            if not line.strip() or line.startswith('#'):
                continue
            kind, op, addr_str, size_str = line.split()
            addr = int(addr_str, 16)
            size = int(size_str)
            if kind == 'I':
                icache.fetch(addr)
            else:
                dcache.access(addr, size)

    # Calculate miss rates
    total_i = icache.hits + icache.misses
    total_d = dcache.hits + dcache.misses
    i_miss_rate = icache.misses / total_i if total_i else 0.0
    d_miss_rate = dcache.misses / total_d if total_d else 0.0

    # Record results to CSV
    results = {
        'I_Hits': icache.hits,
        'I_Misses': icache.misses,
        'I_Miss_Rate': f"{i_miss_rate:.4f}",
        'I_Prefetches': icache.prefetch_count,
        'I_Prefetch_Hits': icache.prefetch_hits,
        'D_Hits': dcache.hits,
        'D_Misses': dcache.misses,
        'D_Miss_Rate': f"{d_miss_rate:.4f}",
        'D_Unaligned': dcache.unaligned_count,
        'D_Penalty': dcache.total_penalty
    }
    csv_path = 'results.csv'
    file_exists = os.path.isfile(csv_path)
    with open(csv_path, 'a', newline='') as csvfile:
        writer = csv.DictWriter(csvfile, fieldnames=results.keys())
        if not file_exists:
            writer.writeheader()
        writer.writerow(results)

    # Print summary to console
    print("=== I-Cache ===")
    print(f"Hits       : {icache.hits}")
    print(f"Misses     : {icache.misses}")
    print(f"Miss Rate  : {i_miss_rate:.2%}")
    print(f"Prefetches Issued : {icache.prefetch_count}")
    if icache.prefetch_count:
        print(f"Prefetch Hit Rate : {icache.prefetch_hits/icache.prefetch_count:.2%}\n")

    print("=== D-Cache ===")
    print(f"Hits              : {dcache.hits}")
    print(f"Misses            : {dcache.misses}")
    print(f"Miss Rate         : {d_miss_rate:.2%}")
    print(f"Unaligned Accesses: {dcache.unaligned_count}")
    print(f"Total Penalty     : {dcache.total_penalty}")

if __name__ == "__main__":
    main()