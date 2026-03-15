#include <algorithm>
#include <cmath>
#include <cstdint>
#include <numeric>
#include <vector>

#include "base/base.h"
#include "dram_controller/controller.h"
#include "dram_controller/plugin.h"

namespace Ramulator {

class RequestDistribution : public IControllerPlugin, public Implementation {
  RAMULATOR_REGISTER_IMPLEMENTATION(
    IControllerPlugin,
    RequestDistribution,
    "RequestDistribution",
    "Tracks how completed read/write requests are distributed across ranks and banks."
  )

  private:
    IDRAM* m_dram = nullptr;

    bool m_count_reads = true;
    bool m_count_writes = true;

    int m_rank_level = -1;
    int m_bankgroup_level = -1;
    int m_bank_level = -1;

    int m_num_ranks = -1;
    int m_num_bankgroups = 1;
    int m_num_banks_per_group = -1;
    int m_num_banks_per_rank = -1;

    uint64_t s_total_tracked_reqs = 0;
    std::vector<uint64_t> s_rank_request_counts;
    std::vector<uint64_t> s_bank_request_counts;

    uint64_t s_bank_count_min = 0;
    uint64_t s_bank_count_max = 0;
    uint64_t s_nonzero_bank_count = 0;
    double s_bank_count_mean = 0.0;
    double s_bank_count_stddev = 0.0;
    double s_bank_count_cv = 0.0;
    double s_bank_count_gini = 0.0;
    double s_bank_top1_share = 0.0;
    double s_bank_top4_share = 0.0;
    double s_bank_top8_share = 0.0;
    double s_bank_top10pct_share = 0.0;
    double s_bank_top25pct_share = 0.0;

  public:
    void init() override {
      m_count_reads = param<bool>("count_reads").default_val(true);
      m_count_writes = param<bool>("count_writes").default_val(true);
    };

    void setup(IFrontEnd* frontend, IMemorySystem* memory_system) override {
      m_ctrl = cast_parent<IDRAMController>();
      m_dram = m_ctrl->m_dram;

      m_rank_level = m_dram->m_levels("rank");
      m_bank_level = m_dram->m_levels("bank");
      m_bankgroup_level = m_dram->m_levels("bankgroup");

      m_num_ranks = m_dram->get_level_size("rank");
      if (m_bankgroup_level != -1) {
        m_num_bankgroups = m_dram->get_level_size("bankgroup");
      }
      m_num_banks_per_group = m_dram->get_level_size("bank");
      m_num_banks_per_rank = m_num_bankgroups * m_num_banks_per_group;

      s_rank_request_counts.resize(m_num_ranks, 0);
      s_bank_request_counts.resize(m_num_ranks * m_num_banks_per_rank, 0);

      register_stat(s_total_tracked_reqs).name("request_distribution_total_reqs");
      register_stat(s_rank_request_counts).name("request_distribution_rank_counts");
      register_stat(s_bank_request_counts).name("request_distribution_bank_counts");
      register_stat(s_bank_count_min).name("request_distribution_bank_min");
      register_stat(s_bank_count_max).name("request_distribution_bank_max");
      register_stat(s_nonzero_bank_count).name("request_distribution_nonzero_banks");
      register_stat(s_bank_count_mean).name("request_distribution_bank_mean");
      register_stat(s_bank_count_stddev).name("request_distribution_bank_stddev");
      register_stat(s_bank_count_cv).name("request_distribution_bank_cv");
      register_stat(s_bank_count_gini).name("request_distribution_bank_gini");
      register_stat(s_bank_top1_share).name("request_distribution_top1_share");
      register_stat(s_bank_top4_share).name("request_distribution_top4_share");
      register_stat(s_bank_top8_share).name("request_distribution_top8_share");
      register_stat(s_bank_top10pct_share).name("request_distribution_top10pct_share");
      register_stat(s_bank_top25pct_share).name("request_distribution_top25pct_share");
    };

    void update(bool request_found, ReqBuffer::iterator& req_it) override {
      if (!request_found || req_it->command != req_it->final_command) {
        return;
      }

      if ((req_it->type_id == Request::Type::Read && !m_count_reads) ||
          (req_it->type_id == Request::Type::Write && !m_count_writes) ||
          (req_it->type_id != Request::Type::Read && req_it->type_id != Request::Type::Write)) {
        return;
      }

      int rank_id = req_it->addr_vec[m_rank_level];
      int bankgroup_id = (m_bankgroup_level == -1) ? 0 : req_it->addr_vec[m_bankgroup_level];
      int bank_id = req_it->addr_vec[m_bank_level];
      int flat_bank_id = bank_id +
                         bankgroup_id * m_num_banks_per_group +
                         rank_id * m_num_banks_per_rank;

      s_total_tracked_reqs++;
      s_rank_request_counts[rank_id]++;
      s_bank_request_counts[flat_bank_id]++;
    };

    void finalize() override {
      if (s_bank_request_counts.empty()) {
        return;
      }

      auto [min_it, max_it] = std::minmax_element(s_bank_request_counts.begin(), s_bank_request_counts.end());
      s_bank_count_min = *min_it;
      s_bank_count_max = *max_it;
      s_nonzero_bank_count = std::count_if(
        s_bank_request_counts.begin(),
        s_bank_request_counts.end(),
        [](uint64_t count) { return count > 0; }
      );

      double total = static_cast<double>(std::accumulate(
        s_bank_request_counts.begin(),
        s_bank_request_counts.end(),
        uint64_t{0}
      ));
      double n = static_cast<double>(s_bank_request_counts.size());
      s_bank_count_mean = total / n;

      double squared_error_sum = 0.0;
      for (uint64_t count : s_bank_request_counts) {
        double diff = static_cast<double>(count) - s_bank_count_mean;
        squared_error_sum += diff * diff;
      }
      s_bank_count_stddev = std::sqrt(squared_error_sum / n);
      s_bank_count_cv = (s_bank_count_mean == 0.0) ? 0.0 : (s_bank_count_stddev / s_bank_count_mean);

      if (total == 0.0) {
        s_bank_count_gini = 0.0;
        return;
      }

      std::vector<uint64_t> sorted_counts = s_bank_request_counts;
      std::sort(sorted_counts.begin(), sorted_counts.end());

      std::vector<uint64_t> descending_counts = sorted_counts;
      std::reverse(descending_counts.begin(), descending_counts.end());
      auto top_k_share = [&descending_counts, total](size_t k) -> double {
        if (descending_counts.empty() || total == 0.0) {
          return 0.0;
        }
        size_t clamped_k = std::min(k, descending_counts.size());
        uint64_t partial_sum = std::accumulate(
          descending_counts.begin(),
          descending_counts.begin() + clamped_k,
          uint64_t{0}
        );
        return static_cast<double>(partial_sum) / total;
      };
      auto top_pct_share = [&top_k_share, n](double pct) -> double {
        size_t k = static_cast<size_t>(std::ceil(n * pct));
        k = std::max<size_t>(1, k);
        return top_k_share(k);
      };

      s_bank_top1_share = top_k_share(1);
      s_bank_top4_share = top_k_share(4);
      s_bank_top8_share = top_k_share(8);
      s_bank_top10pct_share = top_pct_share(0.10);
      s_bank_top25pct_share = top_pct_share(0.25);

      double weighted_sum = 0.0;
      for (size_t i = 0; i < sorted_counts.size(); i++) {
        weighted_sum += static_cast<double>(i + 1) * static_cast<double>(sorted_counts[i]);
      }
      s_bank_count_gini = (2.0 * weighted_sum) / (n * total) - (n + 1.0) / n;
    };
};

}        // namespace Ramulator
