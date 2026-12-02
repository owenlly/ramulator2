#include <vector>

#include "base/base.h"
#include "dram/dram.h"
#include "addr_mapper/addr_mapper.h"
#include "memory_system/memory_system.h"

namespace Ramulator {

class LinearMapperBase : public IAddrMapper {
  public:
    IDRAM* m_dram = nullptr;

    int m_num_levels = -1;          // How many levels in the hierarchy?
    std::vector<int> m_addr_bits;   // How many address bits for each level in the hierarchy?
    Addr_t m_tx_offset = -1;

    int m_col_bits_idx = -1;
    int m_row_bits_idx = -1;


  protected:
    void setup(IFrontEnd* frontend, IMemorySystem* memory_system) {
      m_dram = memory_system->get_ifce<IDRAM>();

      // Populate m_addr_bits vector with the number of address bits for each level in the hierachy
      const auto& count = m_dram->m_organization.count;
      m_num_levels = count.size();
      m_addr_bits.resize(m_num_levels);
      for (size_t level = 0; level < m_addr_bits.size(); level++) {
        m_addr_bits[level] = calc_log2(count[level]);
      }

      // Last (Column) address have the granularity of the prefetch size
      m_addr_bits[m_num_levels - 1] -= calc_log2(m_dram->m_internal_prefetch_size);

      int tx_bytes = m_dram->m_internal_prefetch_size * m_dram->m_channel_width / 8;
      m_tx_offset = calc_log2(tx_bytes);

      // Determine where are the row and col bits for ChRaBaRoCo and RoBaRaCoCh
      try {
        m_row_bits_idx = m_dram->m_levels("row");
      } catch (const std::out_of_range& r) {
        throw std::runtime_error(fmt::format("Organization \"row\" not found in the spec, cannot use linear mapping!"));
      }

      // Assume column is always the last level
      m_col_bits_idx = m_num_levels - 1;
    }

};


class ChRaBaRoCo final : public LinearMapperBase, public Implementation {
  RAMULATOR_REGISTER_IMPLEMENTATION(IAddrMapper, ChRaBaRoCo, "ChRaBaRoCo", "Applies a trival mapping to the address.");

  public:
    void init() override { };

    void setup(IFrontEnd* frontend, IMemorySystem* memory_system) override {
      LinearMapperBase::setup(frontend, memory_system);
    }

    void apply(Request& req) override {
      req.addr_vec.resize(m_num_levels, -1);
      Addr_t addr = req.addr >> m_tx_offset;
      for (int i = m_addr_bits.size() - 1; i >= 0; i--) {
        req.addr_vec[i] = slice_lower_bits(addr, m_addr_bits[i]);
      }
    }
};


class RoBaRaCoCh final : public LinearMapperBase, public Implementation {
  RAMULATOR_REGISTER_IMPLEMENTATION(IAddrMapper, RoBaRaCoCh, "RoBaRaCoCh", "Applies a RoBaRaCoCh mapping to the address.");

  public:
    void init() override { };

    void setup(IFrontEnd* frontend, IMemorySystem* memory_system) override {
      LinearMapperBase::setup(frontend, memory_system);
    }

    void apply(Request& req) override {
      req.addr_vec.resize(m_num_levels, -1);
      Addr_t addr = req.addr >> m_tx_offset;
      req.addr_vec[0] = slice_lower_bits(addr, m_addr_bits[0]);
      req.addr_vec[m_addr_bits.size() - 1] = slice_lower_bits(addr, m_addr_bits[m_addr_bits.size() - 1]);
      for (int i = 1; i <= m_row_bits_idx; i++) {
        req.addr_vec[i] = slice_lower_bits(addr, m_addr_bits[i]);
      }
    }
};


class MOP4CLXOR final : public LinearMapperBase, public Implementation {
  RAMULATOR_REGISTER_IMPLEMENTATION(IAddrMapper, MOP4CLXOR, "MOP4CLXOR", "Applies a MOP4CLXOR mapping to the address.");

  public:
    void init() override { };

    void setup(IFrontEnd* frontend, IMemorySystem* memory_system) override {
      LinearMapperBase::setup(frontend, memory_system);
    }

    void apply(Request& req) override {
      req.addr_vec.resize(m_num_levels, -1);
      Addr_t addr = req.addr >> m_tx_offset;
      req.addr_vec[m_col_bits_idx] = slice_lower_bits(addr, 2);
      for (int lvl = 0 ; lvl < m_row_bits_idx ; lvl++)
          req.addr_vec[lvl] = slice_lower_bits(addr, m_addr_bits[lvl]);
      req.addr_vec[m_col_bits_idx] += slice_lower_bits(addr, m_addr_bits[m_col_bits_idx]-2) << 2;
      req.addr_vec[m_row_bits_idx] = (int) addr;

      int row_xor_index = 0; 
      for (int lvl = 0 ; lvl < m_col_bits_idx ; lvl++){
        if (m_addr_bits[lvl] > 0){
          int mask = (req.addr_vec[m_col_bits_idx] >> row_xor_index) & ((1<<m_addr_bits[lvl])-1);
          req.addr_vec[lvl] = req.addr_vec[lvl] xor mask;
          row_xor_index += m_addr_bits[lvl];
        }
      }
    }
};


class MOP4CLXORRowBits final : public LinearMapperBase, public Implementation {
  RAMULATOR_REGISTER_IMPLEMENTATION(
    IAddrMapper,
    MOP4CLXORRowBits,
    "MOP4CLXORRowBits",
    "Applies a custom interleave mapping that XORs selected row and column bits into channel, bankgroup, and bank."
  );

  private:
    int m_channel_bits_idx = -1;
    int m_channel_row_bit = 22;
    int m_rank_bits_idx = -1;
    int m_bankgroup_bits_idx = -1;
    int m_bank_bits_idx = -1;

  public:
    void init() override {
      m_channel_row_bit = param<int>("channel_row_bit").default_val(22);
      if (m_channel_row_bit != 21 && m_channel_row_bit != 22) {
        throw std::runtime_error("channel_row_bit must be 21 (archived mapping) or 22 (current mapping).");
      }
    };

    void setup(IFrontEnd* frontend, IMemorySystem* memory_system) override {
      LinearMapperBase::setup(frontend, memory_system);

      m_channel_bits_idx = m_dram->m_levels("channel");
      m_rank_bits_idx = m_dram->m_levels("rank");
      m_bankgroup_bits_idx = m_dram->m_levels("bankgroup");
      m_bank_bits_idx = m_dram->m_levels("bank");

      const bool with_bankgroup =
        m_addr_bits[m_channel_bits_idx] == 1 &&
        m_addr_bits[m_bankgroup_bits_idx] == 1 &&
        m_addr_bits[m_bank_bits_idx] == 3 &&
        m_addr_bits[m_col_bits_idx] == 7 &&
        m_addr_bits[m_row_bits_idx] == 18;

      const bool without_bankgroup =
        m_addr_bits[m_channel_bits_idx] == 1 &&
        m_addr_bits[m_bankgroup_bits_idx] == 0 &&
        m_addr_bits[m_bank_bits_idx] == 4 &&
        m_addr_bits[m_col_bits_idx] == 7 &&
        m_addr_bits[m_row_bits_idx] == 18;

      if (!with_bankgroup && !without_bankgroup) {
        throw std::runtime_error(
          "MOP4CLXORRowBits requires either "
          "(channel=1, bankgroup=1, bank=3, column=7, row=18) or "
          "(channel=1, bankgroup=0, bank=4, column=7, row=18)."
        );
      }
    }

    void apply(Request& req) override {
      req.addr_vec.resize(m_num_levels, -1);
      const Addr_t pa = req.addr;
      auto bit = [pa](int idx) -> int {
        return static_cast<int>((pa >> idx) & 0x1);
      };
      auto bits = [pa](int hi, int lo) -> int {
        return static_cast<int>((pa >> lo) & ((Addr_t(1) << (hi - lo + 1)) - 1));
      };

      int channel = -1;
      int bankgroup = 0;
      int bank = -1;
      const int column = (bits(17, 13) << 2) | bits(7, 6);
      const int row = bits(35, 18);

      if (m_addr_bits[m_bankgroup_bits_idx] == 1) {
        // Mapping on physical address bits:
        // channel = PA[8] ^ PA[6] ^ PA[channel_row_bit]
        // bg      = PA[7] ^ PA[22]
        // bank    = PA[11:9] ^ PA[20:18]
        // col     = {PA[17:13], PA[7:6]}
        // row     = PA[35:18]
        channel = bit(8) ^ bit(6) ^ bit(m_channel_row_bit);
        bankgroup = bit(7) ^ bit(22);
        bank = bits(11, 9) ^ bits(20, 18);
      } else {
        // Mapping on physical address bits without bankgroups:
        // channel = PA[8] ^ PA[6] ^ PA[channel_row_bit]
        // bank    = PA[12:9] ^ PA[21:18]
        // col     = {PA[17:13], PA[7:6]}
        // row     = PA[35:18]
        channel = bit(8) ^ bit(6) ^ bit(m_channel_row_bit);
        bank = bits(12, 9) ^ bits(21, 18);
      }

      req.addr_vec[m_channel_bits_idx] = channel;
      req.addr_vec[m_rank_bits_idx] = 0;
      req.addr_vec[m_bankgroup_bits_idx] = bankgroup;
      req.addr_vec[m_bank_bits_idx] = bank;
      req.addr_vec[m_row_bits_idx] = row;
      req.addr_vec[m_col_bits_idx] = column;
    }
};


class ChRaBgCoBaRo final : public LinearMapperBase, public Implementation {
  RAMULATOR_REGISTER_IMPLEMENTATION(
    IAddrMapper,
    ChRaBgCoBaRo,
    "ChRaBgCoBaRo",
    "Maps physical addresses as channel, rank, bankgroup, column, bank, row after burst offset removal."
  );

  private:
    int m_channel_bits_idx = -1;
    int m_rank_bits_idx = -1;
    int m_bankgroup_bits_idx = -1;
    int m_bank_bits_idx = -1;

  public:
    void init() override { };

    void setup(IFrontEnd* frontend, IMemorySystem* memory_system) override {
      LinearMapperBase::setup(frontend, memory_system);

      m_channel_bits_idx = m_dram->m_levels("channel");
      m_rank_bits_idx = m_dram->m_levels("rank");
      m_bankgroup_bits_idx = m_dram->m_levels("bankgroup");
      m_bank_bits_idx = m_dram->m_levels("bank");
    }

    void apply(Request& req) override {
      req.addr_vec.resize(m_num_levels, -1);
      if (m_addr_bits[m_channel_bits_idx] == 1 &&
          m_addr_bits[m_rank_bits_idx] == 0 &&
          m_addr_bits[m_bankgroup_bits_idx] == 0 &&
          m_addr_bits[m_bank_bits_idx] == 4 &&
          m_addr_bits[m_col_bits_idx] == 7 &&
          m_addr_bits[m_row_bits_idx] == 18) {
        const Addr_t pa = req.addr;
        auto bit = [pa](int idx) -> int {
          return static_cast<int>((pa >> idx) & 0x1);
        };
        auto bits = [pa](int hi, int lo) -> int {
          return static_cast<int>((pa >> lo) & ((Addr_t(1) << (hi - lo + 1)) - 1));
        };

        // Mapping on physical address bits:
        // channel = PA[6]
        // bank    = {PA[17], PA[16], PA[15], PA[7]}
        // col     = PA[14:8]
        // row     = PA[35:18]
        req.addr_vec[m_channel_bits_idx] = bit(6);
        req.addr_vec[m_rank_bits_idx] = 0;
        req.addr_vec[m_bankgroup_bits_idx] = 0;
        req.addr_vec[m_col_bits_idx] = bits(14, 8);
        req.addr_vec[m_bank_bits_idx] = (bits(17, 15) << 1) | bit(7);
        req.addr_vec[m_row_bits_idx] = bits(35, 18);
        return;
      }

      Addr_t addr = req.addr >> m_tx_offset;
      req.addr_vec[m_channel_bits_idx] = slice_lower_bits(addr, m_addr_bits[m_channel_bits_idx]);
      req.addr_vec[m_rank_bits_idx] = slice_lower_bits(addr, m_addr_bits[m_rank_bits_idx]);
      req.addr_vec[m_bankgroup_bits_idx] = slice_lower_bits(addr, m_addr_bits[m_bankgroup_bits_idx]);
      req.addr_vec[m_col_bits_idx] = slice_lower_bits(addr, m_addr_bits[m_col_bits_idx]);
      req.addr_vec[m_bank_bits_idx] = slice_lower_bits(addr, m_addr_bits[m_bank_bits_idx]);
      req.addr_vec[m_row_bits_idx] = slice_lower_bits(addr, m_addr_bits[m_row_bits_idx]);
    }
};

}   // namespace Ramulator
