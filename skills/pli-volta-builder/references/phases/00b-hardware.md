# Phase 0b: Hardware readiness

**Entry:** intake has the card list. Old datacenter cards on used boards, switch cards and risers fail in ways a
software session does not see: here a card ran at half its link width until a switch card was moved, NVLink links raised
errors, every card dropped off the bus after a crash, and power supplies tripped under full load.

**Goal:** every card at its expected link, the power budget known, no open fault; and a list of hardware settings the
owner may want to try.

## Check (read-only; the owner runs anything that needs root and is not already allowed)

- **PCIe link per card:** `sudo lspci -vv -s <bus>` for each card: `LnkSta` (current speed and width) against `LnkCap`
  (what the card can do). A card at x8 where it can do x16, or at Gen1 speed, is a fault to report.
  `nvidia-smi --query-gpu=index,pcie.link.gen.current,pcie.link.width.current --format=csv` gives a quick view (read
  it under load: idle cards drop their link speed).
- **NVLink:** `nvidia-smi nvlink -s` (link state and speed per link) and `nvidia-smi nvlink -e` (error counters, if
  supported); `nvidia-smi topo -m` for which cards share a board.
- **Faults so far:** `journalctl -k | grep -i xid` (Xid errors, with their numbers; when `journalctl -k` alone shows no
  line either, you may not read the log: that is not "no faults"), cards missing from
  `nvidia-smi --query-gpu=index,name,memory.total --format=csv` compared with the count expected, ECC counters
  (`nvidia-smi -q -d ECC`). `nvidia-smi -L` and `nvidia-smi nvlink` print every card's identifier: not into a file, a
  log or a page.
- **ACS** on the PCIe switches above the cards (`lspci -vvv | grep -i acsctl`): redirect hangs card-to-card traffic.
- **Power budget:** each card's limit times the number of cards on each power supply and each circuit, against the
  supply's and the circuit's rating, with margin for the host. Old servers on household circuits trip under full load:
  say which combination of cards may run at full load at once.
- **Thermals:** temperature and clock throttle reasons under a short load (`nvidia-smi -q -d PERFORMANCE`).
- **What each card gives:** `probes/volta_probe.cu`, through the door, a minute a card. One that stays well below the
  table in `volta-facts.md`, or below its neighbours at the same power limit, is looked into before the engine is blamed:
  cards of one board held 1,264 and 1,301 MHz at the same work (MEASURED), and the slower one is the one the others wait
  for.

## Hardware settings as measured levers (gate 1: the owner applies them)

Power caps, clocks, memory clocks where adjustable, the placement of switch cards and risers, BIOS settings (PCIe
generation, ACS, power profiles) and host memory speed can each change speed. Each is an idea like any other, with one
difference: the agent proposes, the OWNER applies; measured before and after under the same everything else, losses
written down too. A power cap mostly moves prompt reading; writing, bound by memory, moves less.

Two that are easily forgotten:

- **The memory clock of a V100** can be raised with a public tool; writing is bound by memory, so it gains most.
  MEASURED on one V100-SXM2-32GB: 877.5 -> 1,053 MHz read 868 -> 1,039 GB/s. One board of ours first ran too hot, and
  one of our twelve cards never held it: double-bit errors at 1,053, at 1,039.5 and at 1,012.5 MHz, three pages
  retired for good. The tests had not foreseen it. Three full memory passes were clean before the first error, five
  minutes of exact sums before the last, which came some 40 seconds into three chats writing. **A clean memory test
  does not show that a card holds its clock under a server.** So: card by card, with the owner's word for that risk;
  the ECC counters before, after, and again after the first hours of serving; and a card that has failed once goes
  back to its stock clock for good. [v100-memory-clock](https://github.com/ProprietaryLegal/v100-memory-clock).
- **Processors that fall asleep between two steps.** A small program that holds `/dev/cpu_dma_latency` open with 0 keeps
  them awake (4,527 falls into C2 a second without it, 0 with it). It needs root and costs power at rest, so it is the
  owner's. Here it gave nothing we could show: a round +0.03 %, a turn -0.06 % (MEASURED). On another machine it may
  differ; it can be turned on and off while the server runs.

## Writes

The hardware table in `BUILD-STATE.md`: per card, index, board, link (current / capable), NVLink state, temperature
under load, what the probe measured, faults; the power budget per supply and circuit; the hardware levers proposed,
applied and measured.

## Gate to phase 1

Every card at its expected link and visible, no unexplained Xid line, the power budget written down. A fault found
here is reported to the owner and fixed (or accepted in writing) before the first boot.
