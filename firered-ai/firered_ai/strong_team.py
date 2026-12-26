"""An overpowered party for continuity runs (--strong-team).

With the hack's harder bosses the playtester's simple battling can't get far,
so a continuity run swaps in a strong party once the starter is received. Fights
then never block it, and the run checks the story, scripts and hack features
from start to finish. Difficulty is left to the balance bot (tools/balance).

The party file is the game's own 600 bytes of gPlayerParty (six 100-byte
Pokémon), e.g. dumped from a run where the game built them. Each Pokémon is
re-signed with the player's Trainer ID and name, so it counts as theirs and
obeys whatever badges they have. Its data stays encrypted and checksummed the
way the game expects.
"""

from __future__ import annotations

import struct

from . import ram
from .ram import BOX_OT_ID, BOX_PERSONALITY, BOX_SECURE, MON_SIZE, SB1_VARS, VARS_START, _u32

BOX_OT_NAME = 0x14  # 7 bytes
SB2_PLAYER_NAME = 0x0  # 8 bytes
SB2_TRAINER_ID = 0xA  # 4 bytes


def resign(raw: bytes, ot_id: int, ot_name: bytes) -> bytes:
    """One Pokémon with a new Trainer ID and name, its secure data re-encrypted to match."""
    personality, old_ot = struct.unpack_from("<II", raw, BOX_PERSONALITY)
    old_key, new_key = personality ^ old_ot, personality ^ ot_id
    words = struct.unpack_from("<12I", raw, BOX_SECURE)
    out = bytearray(raw)
    struct.pack_into("<12I", out, BOX_SECURE, *(w ^ old_key ^ new_key for w in words))
    struct.pack_into("<I", out, BOX_OT_ID, ot_id)
    out[BOX_OT_NAME:BOX_OT_NAME + 7] = ot_name[:7]
    return bytes(out)


def inject(emu, addresses: dict, party: bytes) -> None:
    """Replace the player's party with `party` (whole Pokémon, 100 bytes each)."""
    sb2 = _u32(emu.read, addresses["gSaveBlock2Ptr"])
    name = emu.read(sb2 + SB2_PLAYER_NAME, 8)
    ot_id = struct.unpack("<I", emu.read(sb2 + SB2_TRAINER_ID, 4))[0]
    n = min(6, len(party) // MON_SIZE)
    data = b"".join(resign(party[i * MON_SIZE:(i + 1) * MON_SIZE], ot_id, name) for i in range(n))
    data = data.ljust(6 * MON_SIZE, b"\0")
    memory = emu.env.data.memory
    base = addresses["gPlayerParty"]
    for i, b in enumerate(data):
        memory.assign(base + i, "|u1", b)
    memory.assign(addresses["gPlayerPartyCount"], "|u1", n)
    emu._invalidate()


def wanted(s, game) -> bool:
    """Swap the party in now: the starter has been received, no battle is on, and the
    party isn't already the strong one."""
    f = game.flags.get("SYS_POKEMON_GET")
    return (s.valid and not s.in_battle and f is not None and s.flag(f) and bool(s.party)
            and max(m.level for m in s.party) < 100)


def worn(s) -> bool:
    """The strong party needs a top-up (out of battle): someone hurt, fainted, poisoned, or a
    move nearly out of PP. Continuity runs go hours without a Pokémon Center otherwise."""
    if not s.valid or s.in_battle or not s.party or min(m.level for m in s.party) < 100:
        return False
    return any(m.hp < m.max_hp or m.status or (m.pp and min(m.pp) <= 2) for m in s.party)


def keep_repel(emu, addresses: dict, game, s) -> None:
    """Keep a Repel going, so wild battles don't eat a continuity run's presses."""
    var = game.vars.get("REPEL_STEP_COUNT")
    if var is None or not s.valid or s.in_battle or s.var(var) >= 50:
        return
    sb1 = _u32(emu.read, addresses["gSaveBlock1Ptr"])
    a = sb1 + SB1_VARS + 2 * (var - VARS_START)
    emu.env.data.memory.assign(a, "|u1", 200)
    emu.env.data.memory.assign(a + 1, "|u1", 0)
    emu._invalidate()


DEX_FILL = 80  # Kanto entries marked caught after the Hall of Fame (Oak's National Dex wants 60)


def fill_dex(emu, addresses: dict, game, s) -> bool:
    """After the Hall of Fame, mark the first Kanto Pokédex entries seen and caught, so Oak
    hands over the National Pokédex (60 caught) and the Sevii story can go on: a continuity
    run with the strong party doesn't catch anything. True if it wrote anything."""
    clear = game.flags.get("SYS_GAME_CLEAR")
    if clear is None or not s.valid or s.in_battle or not s.flag(clear) or s.dex_owned >= 60:
        return False
    sb2 = _u32(emu.read, addresses["gSaveBlock2Ptr"])
    lay = game.layout
    for off in (lay["sb2_dex_owned"], lay["sb2_dex_seen"]):
        flags = bytearray(emu.read(sb2 + off, (DEX_FILL + 7) // 8))
        for n in range(DEX_FILL):
            flags[n // 8] |= 1 << (n % 8)
        for i, v in enumerate(flags):
            emu.env.data.memory.assign(sb2 + off + i, "|u1", v)
    emu._invalidate()
    return True


def _set_bit(emu, base: int, n: int, on: bool) -> None:
    a = base + n // 8
    v = emu.read(a, 1)[0]
    emu.env.data.memory.assign(a, "|u1", v | 1 << (n % 8) if on else v & ~(1 << (n % 8)))
    emu._invalidate()


def assist_story(emu, addresses: dict, game, s) -> bool:
    """Vanilla Sevii steps a continuity run takes as read, once the Rainbow Pass is in hand
    (the hack changes neither, and the bot can't do them):
    - Ruin Valley: Cut from the party menu, facing the Dotted Hole's braille.
    - Icefall Cave: Lorelei and the Rockets, past thin ice and a waterfall (the scene's
      outcome: the Rockets and the Ruin Valley scientist gone, Lorelei home).
    Doors and people change when their map next loads. True if it wrote anything."""
    from .ram import SB1_FLAGS
    rainbow = game.flags.get("SYS_SEVII_MAP_4567")
    if rainbow is None or not s.valid or s.in_battle or not s.flag(rainbow):
        return False
    sb1 = _u32(emu.read, addresses["gSaveBlock1Ptr"])
    wrote = False
    n = game.flags.get("USED_CUT_ON_RUIN_VALLEY_BRAILLE")
    if n is not None and not s.flag(n):
        _set_bit(emu, sb1 + SB1_FLAGS, n, True)
        wrote = True
    v = game.vars.get("MAP_SCENE_ICEFALL_CAVE_BACK")
    if v is not None and s.var(v) < 1:  # once, as the scene does it
        for name, on in (("HIDE_ICEFALL_CAVE_ROCKETS", True), ("HIDE_ICEFALL_CAVE_LORELEI", True),
                         ("HIDE_RUIN_VALLEY_SCIENTIST", True), ("HIDE_LORELEI_IN_HER_HOUSE", False)):
            f = game.flags.get(name)
            if f is not None:
                _set_bit(emu, sb1 + SB1_FLAGS, f, on)
        a = sb1 + SB1_VARS + 2 * (v - VARS_START)
        emu.env.data.memory.assign(a, "|u1", 1)
        emu.env.data.memory.assign(a + 1, "|u1", 0)
        emu._invalidate()
        wrote = True
    return wrote


def set_money(emu, addresses: dict, game, amount: int) -> None:
    """Set the player's money (stored XOR the save's encryption key)."""
    lay = {**ram.VANILLA_LAYOUT, **(game.layout or {})}
    sb1 = int.from_bytes(emu.read(addresses["gSaveBlock1Ptr"], 4), "little")
    sb2 = int.from_bytes(emu.read(addresses["gSaveBlock2Ptr"], 4), "little")
    key = int.from_bytes(emu.read(sb2 + lay["sb2_encryption_key"], 4), "little")
    emu.env.data.memory.assign(sb1 + ram.SB1_MONEY, "<u4", (amount ^ key) & 0xFFFFFFFF)
    emu._invalidate()
