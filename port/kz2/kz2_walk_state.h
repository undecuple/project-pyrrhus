/* Killzone 2 port, an earlier change: the walker's render-state setters with a per-context shadow (decomp an earlier change,
 * design note "Option B"). Header only, so a host test (tools/runtime/test_walk_state.c) can build it on a synthetic
 * ring; the runtime side is port/kz2/kz2_walk_state.cpp.
 *
 * The setters (1.29 EBOOT): each appends one or two RSX method packets at the command context's current pointer
 * (ctx+8, end ctx+4) and, when they do not fit, first calls the context's buffer-full wrapper @0x00398480(ctx, words);
 * a non-zero low byte from it means "gave up" and nothing is written. No setter compares or keeps the value it writes.
 *   @0x00399E98 (ctx, method, v)   method, v & 0xFF                          (8 bytes)
 *   @0x00399920 (ctx, a)           0x324 colour mask from a's low 4 bits, 0x370 a & 0xFFF0       (16)
 *   @0x0039B5E8 (ctx, a)           0x1830 a                                  (8)
 *   @0x0039B568 (ctx, a)           0x1834 a                                  (8)
 *   @0x00399898 (ctx, a)           0xA70 a & 0xFF                            (8)
 *   @0x00399340 (ctx, a)           0xA6C a                                   (8)
 *   @0x00399C30 (ctx, a)           0x310 a & 1, 0x36C a & 0xE                (16)
 *   @0x00399B78 (ctx, a, b, c, d)  0x314 count 2: c << 16 | a, d << 16 | b   (12)
 *   @0x00399AE0 (ctx, a, b)        0x320 b << 16 | a                         (8)
 *   @0x00399CC8 (ctx, a, b)        0x308 count 2: a, b                       (12)
 *   @0x00399DE8 (ctx, a, b, c)     0x1D78 (a & 0xFF) | (b << 4 & 0xFF0) | (c << 8 & 0xFF00)   (8)
 * Clean-room C written from the method table (docs/completed or kz2-decomp decomp-harness.md "An earlier change") and
 * the harness's proven behaviour; no game-derived code. Colour mask word: bit 0 -> bit 24, 1 -> 16, 2 -> 8, 3 -> 0.
 *
 * KZ2_WALK_STATE_FILTER (read by the .cpp):
 *   0 (default): the lifted bodies run; nothing here is touched (the .cpp tests the mode first).
 *   1: these C bodies run; a packet is left out when its key is filtered, its shadow is valid and its words equal the
 *      shadow. Filtered: 0x328 0x348 0x324 0x370 0x310 0x36C 0x314 0x320 0xA70 0xA74 0xA6C 0x304 0x308 0xA68.
 *      Tracked, never left out (side effects unknown): 0x183C 0x1830 0x1834 0x1D78.
 *   2: the lifted bodies run (ring unchanged) and the words they wrote are compared with these C bodies ("mismatch");
 *      everything else is counted as in mode 1 ("redundant" = would have been left out).
 * Validity of a shadow entry: the RSX method stream between our last write on that context and the current pointer
 * holds no write to one of its registers. Checked at each setter call by walking the ring words from the position
 * after our last write ("checked") to current: every word must be an increment or non-increment method header with a
 * count > 0 and a method other than 0 (object bind); its data words are skipped. A header that touches a tracked
 * register clears that key; anything else (jump, call, return, a runtime flip marker, a zero word, a packet running
 * past current) clears all keys. All keys are also cleared when: the buffer-full wrapper ran on any context since
 * (global epoch, kz2_ws_note_flush), the flip count changed, begin / callback / ctx+0x1C changed, current went back,
 * or more than KZ2_WS_WALK_MAX bytes were written since (not walked).
 * ASSUMPTION (design note): nothing fills a ring hole after it was written past (SPU-built segments are reached by
 * call/jump, which clears everything); RSX state methods are plain register writes, so a left-out write of the value
 * the register already holds changes nothing.
 *
 * The includer defines, before including:
 *   KZ2_WS_RD(ea) / KZ2_WS_WR(ea, v)   32-bit guest read / write
 *   KZ2_WS_FLUSH(g, ctx, n)            the buffer-full wrapper @0x00398480(ctx, n), returns its r3 (uint32_t)
 *   KZ2_WS_CALL_LIFTED(g, id)          the lifted setter body for id (modes 0 and 2), registers as at entry
 *   KZ2_WS_FLIPS()                     flip count (uint32_t)
 *   KZ2_WS_NOW_MS()                    monotonic milliseconds (uint64_t), for the 10 s lines
 * g is passed through untouched (ppu_context* in the runtime). */
#pragma once
#include <stdint.h>
#include <stdio.h>
#include <string.h>

enum { KZ2_WS_E98, KZ2_WS_920, KZ2_WS_B5E8, KZ2_WS_B568, KZ2_WS_898, KZ2_WS_340, KZ2_WS_C30, KZ2_WS_B78, KZ2_WS_AE0,
       KZ2_WS_CC8, KZ2_WS_DE8, KZ2_WS_NSET };
static const uint32_t kz2_ws_setter_ea[KZ2_WS_NSET] = { 0x00399E98u, 0x00399920u, 0x0039B5E8u, 0x0039B568u, 0x00399898u,
    0x00399340u, 0x00399C30u, 0x00399B78u, 0x00399AE0u, 0x00399CC8u, 0x00399DE8u };

/* Keys: the method of each packet a setter writes. 0..13 filtered, 14..17 tracked only, 18 = 0x399E98 with any other
 * method (never filtered; if it touches a tracked register it clears that key). */
#define KZ2_WS_NFILT 14
#define KZ2_WS_NTRACK 18
#define KZ2_WS_OTHER 18
#define KZ2_WS_NKEY 19
static const uint16_t kz2_ws_key_method[KZ2_WS_NKEY] = { 0x328, 0x348, 0x324, 0x370, 0x310, 0x36C, 0x314, 0x320, 0xA70,
    0xA74, 0xA6C, 0x304, 0x308, 0xA68, 0x183C, 0x1830, 0x1834, 0x1D78, 0 };

#define KZ2_WS_WALK_MAX 16384u   /* bytes walked at most per call; more = all keys cleared ("far") */
#define KZ2_WS_NCTX 8            /* contexts with a shadow; more are "untracked" (written in full) */
#define KZ2_WS_NTHR 8            /* named host threads in the counters; more share the last row */

/* Ring head: one or two packets per setter call. */
typedef struct kz2_ws_part { int key; uint32_t n; uint32_t w[3]; } kz2_ws_part;   /* n words, w[0] = header */
typedef struct kz2_ws_call { kz2_ws_part p[2]; int np; uint32_t words; } kz2_ws_call;

static inline int kz2_ws_key_of(uint32_t method)
{
    for (int k = 0; k < KZ2_WS_NTRACK; k++) if (kz2_ws_key_method[k] == method) return k;
    return KZ2_WS_OTHER;
}
static inline void kz2_ws_part1(kz2_ws_call* c, int key, uint32_t hdr, uint32_t v)
{
    kz2_ws_part* p = &c->p[c->np++];
    p->key = key; p->n = 2; p->w[0] = hdr; p->w[1] = v; p->w[2] = 0;
    c->words += 2;
}
static inline void kz2_ws_part2(kz2_ws_call* c, int key, uint32_t hdr, uint32_t v0, uint32_t v1)
{
    kz2_ws_part* p = &c->p[c->np++];
    p->key = key; p->n = 3; p->w[0] = hdr; p->w[1] = v0; p->w[2] = v1;
    c->words += 3;
}
/* The packets setter `id` writes for arguments a[0..3] (r4..r7, low 32 bits). */
static inline void kz2_ws_build(kz2_ws_call* c, int id, const uint32_t* a)
{
    c->np = 0; c->words = 0;
    switch (id) {
    case KZ2_WS_E98: kz2_ws_part1(c, kz2_ws_key_of(a[0]), a[0] | 0x40000u, a[1] & 0xFFu); break;
    case KZ2_WS_920: {
        const uint32_t m = a[0];
        const uint32_t cm = ((m & 1u) << 24) | (((m >> 1) & 1u) << 16) | (((m >> 2) & 1u) << 8) | ((m >> 3) & 1u);
        kz2_ws_part1(c, 2, 0x40324u, cm);
        kz2_ws_part1(c, 3, 0x40370u, m & 0xFFF0u);
        break;
    }
    case KZ2_WS_B5E8: kz2_ws_part1(c, 15, 0x41830u, a[0]); break;
    case KZ2_WS_B568: kz2_ws_part1(c, 16, 0x41834u, a[0]); break;
    case KZ2_WS_898:  kz2_ws_part1(c, 8, 0x40A70u, a[0] & 0xFFu); break;
    case KZ2_WS_340:  kz2_ws_part1(c, 10, 0x40A6Cu, a[0]); break;
    case KZ2_WS_C30:
        kz2_ws_part1(c, 4, 0x40310u, a[0] & 1u);
        kz2_ws_part1(c, 5, 0x4036Cu, a[0] & 0xEu);
        break;
    case KZ2_WS_B78:  kz2_ws_part2(c, 6, 0x80314u, (a[2] << 16) | a[0], (a[3] << 16) | a[1]); break;
    case KZ2_WS_AE0:  kz2_ws_part1(c, 7, 0x40320u, (a[1] << 16) | a[0]); break;
    case KZ2_WS_CC8:  kz2_ws_part2(c, 12, 0x80308u, a[0], a[1]); break;
    default:          kz2_ws_part1(c, 17, 0x41D78u, (a[0] & 0xFFu) | ((a[1] << 4) & 0xFF0u) | ((a[2] << 8) & 0xFF00u)); break;
    }
}

/* Register (method offset / 4, 0..0x7FF) -> mask of the keys that hold it. */
static uint32_t kz2_ws_reg_keys[0x800];
static int kz2_ws_reg_ready;
static inline void kz2_ws_reg_init(void)
{
    /* Only ORs bits into a zero-initialised table, so threads that run it at once build the same table; each reader
     * runs its own pass first. */
    if (__atomic_load_n(&kz2_ws_reg_ready, __ATOMIC_ACQUIRE)) return;
    for (int k = 0; k < KZ2_WS_NTRACK; k++) {
        const uint32_t m = kz2_ws_key_method[k];
        kz2_ws_reg_keys[m >> 2] |= 1u << k;
        if (m == 0x314 || m == 0x308) kz2_ws_reg_keys[(m + 4) >> 2] |= 1u << k;   /* the count-2 packets */
    }
    __atomic_store_n(&kz2_ws_reg_ready, 1, __ATOMIC_RELEASE);
}
/* Keys whose registers a packet touches (method m, count n, non-increment ni). */
static inline uint32_t kz2_ws_touch(uint32_t m, uint32_t n, int ni)
{
    uint32_t last = ni ? m : m + 4u * (n - 1u);
    if (last > 0x1FFCu) last = 0x1FFCu;
    if (last < 0x304u || m > 0x1D78u) return 0;
    uint32_t mask = 0;
    for (uint32_t r = m; r <= last; r += 4) mask |= kz2_ws_reg_keys[r >> 2];
    return mask;
}

/* Why the shadow was cleared at a call (counted per key of the call). */
enum { KZ2_WS_OK, KZ2_WS_R_FIRST, KZ2_WS_R_FLUSH, KZ2_WS_R_FLIP, KZ2_WS_R_BASE, KZ2_WS_R_BACK, KZ2_WS_R_FAR,
       KZ2_WS_R_JUMP, KZ2_WS_R_NOP, KZ2_WS_R_OBJECT, KZ2_WS_R_TORN, KZ2_WS_R_POISON, KZ2_WS_NREASON };
static const char* const kz2_ws_reason_name[KZ2_WS_NREASON] = { "ok", "first", "flush", "flip", "base", "back", "far",
    "jump", "nop", "object", "torn", "contended" };

/* Per context state (under the slot's lock). */
typedef struct kz2_ws_ctx {
    uint32_t live, begin, cb, x1c, checked, epoch, flips;
    uint32_t valid;                    /* bit per key 0..17: shadow equals the register */
    uint32_t has_last;                 /* bit per key: last[] holds a previous call's words ("same" counts) */
    uint32_t sh[KZ2_WS_NTRACK][3], shn[KZ2_WS_NTRACK];
    uint32_t last[KZ2_WS_NTRACK][3], lastn[KZ2_WS_NTRACK];
    /* block of 16 calls (path 1 = head 0xB76B68, 2 = class-2 0x536A70) */
    int blk_path, blk_pos;
    uint32_t blk_w[48], blk_n, blk_bytes;
    uint32_t prev_w[48], prev_n; int prev_ok;
} kz2_ws_ctx;

typedef struct kz2_ws_slot {
    uint32_t ctx_ea;                   /* 0 = free; set once (CAS) */
    int busy;                          /* lock: 1 = a thread is inside */
    int poison;                        /* a contended writer wrote this ring: clear everything at the next sync */
    kz2_ws_ctx s;
} kz2_ws_slot;

/* Counters per (ctx slot, thread slot, key); each row is written by one thread only. */
typedef struct kz2_ws_cnt {
    uint64_t calls, same, redundant, skipped, bytes, bytes_full, mismatch, gaveup;
    uint64_t why[KZ2_WS_NREASON];
    uint64_t state_hit;                /* a header from other code touched this key */
} kz2_ws_cnt;
typedef struct kz2_ws_bcnt { uint64_t blocks, same, partial, bytes, bytes_full; } kz2_ws_bcnt;

typedef struct kz2_ws_stats {
    kz2_ws_cnt k[KZ2_WS_NCTX + 1][KZ2_WS_NTHR][KZ2_WS_NKEY];
    kz2_ws_bcnt b[KZ2_WS_NCTX + 1][KZ2_WS_NTHR][3];
    uint64_t contended[KZ2_WS_NTHR], untracked[KZ2_WS_NTHR];
} kz2_ws_stats;

static kz2_ws_slot kz2_ws_slots[KZ2_WS_NCTX];
static kz2_ws_stats kz2_ws_st, kz2_ws_prev;
static uint32_t kz2_ws_epoch;          /* bumped (atomically) around every buffer-full wrapper call */
static char kz2_ws_thr_name[KZ2_WS_NTHR][40];
static int kz2_ws_nthr;

static inline void kz2_ws_note_flush(void) { __atomic_add_fetch(&kz2_ws_epoch, 1u, __ATOMIC_SEQ_CST); }

/* Slot of ctx (claimed on first sight), or -1 when the table is full. */
static inline int kz2_ws_slot_of(uint32_t ctx)
{
    for (int i = 0; i < KZ2_WS_NCTX; i++) {
        uint32_t cur = __atomic_load_n(&kz2_ws_slots[i].ctx_ea, __ATOMIC_ACQUIRE);
        if (cur == ctx) return i;
        if (cur == 0) {
            uint32_t z = 0;
            if (__atomic_compare_exchange_n(&kz2_ws_slots[i].ctx_ea, &z, ctx, 0, __ATOMIC_ACQ_REL, __ATOMIC_ACQUIRE)) {
                fprintf(stderr, "[walk-state] context 0x%08X: shadow slot %d\n", ctx, i);
                return i;
            }
            if (z == ctx) return i;
        }
    }
    return -1;
}

/* Bring s up to the current pointer; returns the reason the shadow was cleared (KZ2_WS_OK = still valid, keys hit
 * by other writers cleared in *hit). */
static inline int kz2_ws_sync(kz2_ws_slot* sl, uint32_t ctx, uint32_t* hit)
{
    kz2_ws_ctx* s = &sl->s;
    const uint32_t cur = KZ2_WS_RD(ctx + 8), beg = KZ2_WS_RD(ctx), cb = KZ2_WS_RD(ctx + 0xC), x1c = KZ2_WS_RD(ctx + 0x1C);
    const uint32_t ep = __atomic_load_n(&kz2_ws_epoch, __ATOMIC_SEQ_CST), fl = KZ2_WS_FLIPS();
    int why = KZ2_WS_OK;
    *hit = 0;
    if (!s->live) why = KZ2_WS_R_FIRST;
    else if (__atomic_exchange_n(&sl->poison, 0, __ATOMIC_ACQ_REL)) why = KZ2_WS_R_POISON;
    else if (ep != s->epoch) why = KZ2_WS_R_FLUSH;
    else if (fl != s->flips) why = KZ2_WS_R_FLIP;
    else if (beg != s->begin || cb != s->cb || x1c != s->x1c) why = KZ2_WS_R_BASE;
    else if (cur < s->checked) why = KZ2_WS_R_BACK;
    else if (cur - s->checked > KZ2_WS_WALK_MAX) why = KZ2_WS_R_FAR;
    else {
        uint32_t p = s->checked;
        while (p < cur) {
            const uint32_t w = KZ2_WS_RD(p), t = w & 0xE0030003u;
            if (t != 0 && t != 0x40000000u) { why = KZ2_WS_R_JUMP; break; }
            const uint32_t n = (w >> 18) & 0x7FFu, m = w & 0x1FFCu;
            if (n == 0) { why = KZ2_WS_R_NOP; break; }
            if (m == 0) { why = KZ2_WS_R_OBJECT; break; }
            *hit |= kz2_ws_touch(m, n, t != 0);
            p += 4u * (1u + n);
        }
        if (why == KZ2_WS_OK && p != cur) why = KZ2_WS_R_TORN;
    }
    if (why != KZ2_WS_OK) s->valid = 0;
    else s->valid &= ~*hit;
    s->live = 1; s->begin = beg; s->cb = cb; s->x1c = x1c; s->checked = cur; s->epoch = ep; s->flips = fl;
    return why;
}

static inline int kz2_ws_words_eq(const uint32_t* a, uint32_t an, const uint32_t* b, uint32_t bn)
{
    return an == bn && a[0] == b[0] && a[1] == b[1] && (an < 3 || a[2] == b[2]);
}

/* After packets were written (by us or the lifted body), ending at the current pointer `cur`. */
static inline void kz2_ws_after(kz2_ws_slot* sl, uint32_t ctx, const kz2_ws_call* c, const int* wrote, uint32_t ep0)
{
    kz2_ws_ctx* s = &sl->s;
    const uint32_t ep = __atomic_load_n(&kz2_ws_epoch, __ATOMIC_SEQ_CST);
    if (ep != ep0) {   /* the buffer-full wrapper ran inside this call: nothing before it is known any more */
        s->valid = 0;
        s->epoch = ep; s->flips = KZ2_WS_FLIPS(); s->begin = KZ2_WS_RD(ctx); s->cb = KZ2_WS_RD(ctx + 0xC);
        s->x1c = KZ2_WS_RD(ctx + 0x1C);
    }
    for (int i = 0; i < c->np; i++) {
        const kz2_ws_part* p = &c->p[i];
        if (p->key == KZ2_WS_OTHER) {   /* a register we track written under another method number */
            const uint32_t t = p->w[0] & 0xE0030003u;
            if (t != 0 && t != 0x40000000u) s->valid = 0;   /* not a plain method header */
            else s->valid &= ~kz2_ws_touch(p->w[0] & 0x1FFCu, 1, 0);
            continue;
        }
        if (!wrote[i]) continue;
        memcpy(s->sh[p->key], p->w, sizeof p->w); s->shn[p->key] = p->n;
        s->valid |= 1u << p->key;
    }
    s->checked = KZ2_WS_RD(ctx + 8);
}

static inline void kz2_ws_block(kz2_ws_slot* sl, int cs, int ts, int id, uint32_t lr, const kz2_ws_call* c, uint32_t bytes)
{
    kz2_ws_ctx* s = &sl->s;
    const int path = (lr >= 0x00B76BF0u && lr < 0x00B76DB0u) ? 1 : (lr >= 0x00537270u && lr < 0x005373D0u) ? 2 : 0;
    const int start = path && id == KZ2_WS_E98 && c->p[0].key == 0;   /* call 1: 0x399E98(0x328) */
    if (start) {
        if (s->blk_pos) kz2_ws_st.b[cs][ts][s->blk_path].partial++;
        s->blk_path = path; s->blk_pos = 0; s->blk_n = 0; s->blk_bytes = 0;
    } else if (!s->blk_pos || path != s->blk_path) {
        if (s->blk_pos) { kz2_ws_st.b[cs][ts][s->blk_path].partial++; s->blk_pos = 0; }
        return;
    }
    for (int i = 0; i < c->np; i++)
        for (uint32_t j = 0; j < c->p[i].n && s->blk_n < 48; j++) s->blk_w[s->blk_n++] = c->p[i].w[j];
    s->blk_bytes += bytes;
    if (++s->blk_pos < 16) return;
    kz2_ws_bcnt* b = &kz2_ws_st.b[cs][ts][path];
    s->blk_pos = 0;
    if (id != KZ2_WS_DE8) { b->partial++; return; }
    b->blocks++; b->bytes += s->blk_bytes; b->bytes_full += 4u * s->blk_n;
    if (s->prev_ok && s->prev_n == s->blk_n && !memcmp(s->prev_w, s->blk_w, 4u * s->blk_n)) b->same++;
    memcpy(s->prev_w, s->blk_w, sizeof s->blk_w); s->prev_n = s->blk_n; s->prev_ok = 1;
}

/* Write the packets with write[i] set at the current pointer (the full set when a flush is needed). Returns 0, or 1
 * when the buffer-full wrapper gave up (nothing written). */
static inline int kz2_ws_emit(void* g, uint32_t ctx, const kz2_ws_call* c, int* write)
{
    (void)g;
    uint32_t words = 0;
    for (int i = 0; i < c->np; i++) if (write[i]) words += c->p[i].n;
    if (!words) return 0;
    uint32_t put = KZ2_WS_RD(ctx + 8);
    const uint32_t end = KZ2_WS_RD(ctx + 4);
    if (put + 4u * c->words > end) {   /* as the original: the full size and its flush, nothing left out */
        for (int i = 0; i < c->np; i++) write[i] = 1;
        words = c->words;
        if (put + 4u * words > end) {
            if (KZ2_WS_FLUSH(g, ctx, c->words) & 0xFFu) return 1;
            put = KZ2_WS_RD(ctx + 8);
        }
    }
    uint32_t q = put;
    for (int i = 0; i < c->np; i++) {
        if (!write[i]) continue;
        for (uint32_t j = 0; j < c->p[i].n; j++, q += 4) KZ2_WS_WR(q, c->p[i].w[j]);
    }
    KZ2_WS_WR(ctx + 8, q);
    return 0;
}

/* One setter call in mode 1 or 2. cs/ts: slot indices are found here; ts = the caller's thread slot. */
static inline void kz2_ws_setter(void* g, int mode, int ts, uint32_t lr, uint32_t ctx, int id, const uint32_t* a)
{
    kz2_ws_call c;
    kz2_ws_build(&c, id, a);
    kz2_ws_reg_init();
    const int si = kz2_ws_slot_of(ctx);
    kz2_ws_slot* sl = si >= 0 ? &kz2_ws_slots[si] : NULL;
    if (sl && __atomic_exchange_n(&sl->busy, 1, __ATOMIC_ACQUIRE)) {   /* another thread is in this context */
        __atomic_store_n(&sl->poison, 1, __ATOMIC_RELEASE);
        kz2_ws_st.contended[ts]++;
        sl = NULL;
    } else if (!sl) kz2_ws_st.untracked[ts]++;
    if (!sl) {   /* no shadow: written in full, as the original */
        if (mode == 2) { KZ2_WS_CALL_LIFTED(g, id); }
        else { int wr[2] = { 1, 1 }; kz2_ws_emit(g, ctx, &c, wr); }
        if (si >= 0) __atomic_store_n(&kz2_ws_slots[si].poison, 1, __ATOMIC_RELEASE);
        return;
    }
    const int cs = si;
    kz2_ws_ctx* s = &sl->s;
    uint32_t hit = 0;
    const int why = kz2_ws_sync(sl, ctx, &hit);
    const uint32_t ep0 = s->epoch, put0 = s->checked;
    int write[2] = { 1, 1 }, red[2] = { 0, 0 };
    for (int i = 0; i < c.np; i++) {
        const kz2_ws_part* p = &c.p[i];
        kz2_ws_cnt* k = &kz2_ws_st.k[cs][ts][p->key];
        k->calls++; k->why[why]++; k->bytes_full += 4u * p->n;
        if (p->key == KZ2_WS_OTHER) continue;
        const uint32_t bit = 1u << p->key;
        if (hit & bit) k->state_hit++;
        if ((s->has_last & bit) && kz2_ws_words_eq(s->last[p->key], s->lastn[p->key], p->w, p->n)) k->same++;
        memcpy(s->last[p->key], p->w, sizeof p->w); s->lastn[p->key] = p->n; s->has_last |= bit;
        if ((s->valid & bit) && kz2_ws_words_eq(s->sh[p->key], s->shn[p->key], p->w, p->n)) {
            red[i] = 1; k->redundant++;
            if (mode == 1 && p->key < KZ2_WS_NFILT) write[i] = 0;
        }
    }
    uint32_t bytes = 0;
    if (mode == 2) {
        KZ2_WS_CALL_LIFTED(g, id);
        const uint32_t put1 = KZ2_WS_RD(ctx + 8), size = 4u * c.words;
        int ok = put1 - put0 == size || (__atomic_load_n(&kz2_ws_epoch, __ATOMIC_SEQ_CST) != ep0 && put1 >= size);
        if (put1 == put0) {   /* the wrapper gave up: nothing written */
            kz2_ws_st.k[cs][ts][c.p[0].key].gaveup++;
            write[0] = write[1] = 0;
        } else {
            uint32_t q = put1 - size;
            for (int i = 0; i < c.np && ok; i++)
                for (uint32_t j = 0; j < c.p[i].n; j++, q += 4) if (KZ2_WS_RD(q) != c.p[i].w[j]) { ok = 0; break; }
            if (!ok) { kz2_ws_st.k[cs][ts][c.p[0].key].mismatch++; s->valid = 0; write[0] = write[1] = 0; }
            bytes = size;
        }
    } else {
        if (kz2_ws_emit(g, ctx, &c, write)) {
            kz2_ws_st.k[cs][ts][c.p[0].key].gaveup++;
            write[0] = write[1] = 0;
        }
        for (int i = 0; i < c.np; i++) if (write[i]) bytes += 4u * c.p[i].n;
        for (int i = 0; i < c.np; i++) if (!write[i] && red[i]) kz2_ws_st.k[cs][ts][c.p[i].key].skipped++;
    }
    for (int i = 0; i < c.np; i++) if (write[i]) kz2_ws_st.k[cs][ts][c.p[i].key].bytes += 4u * c.p[i].n;
    kz2_ws_after(sl, ctx, &c, write, ep0);
    kz2_ws_block(sl, cs, ts, id, lr, &c, bytes);
    __atomic_store_n(&sl->busy, 0, __ATOMIC_RELEASE);
}

/* ---- the [walk-state] lines ---- */
static inline void kz2_ws_sum(const kz2_ws_stats* a, const kz2_ws_stats* b, int cs, int ts, int key, kz2_ws_cnt* o)
{
    const kz2_ws_cnt* x = &a->k[cs][ts][key];
    const kz2_ws_cnt* y = b ? &b->k[cs][ts][key] : NULL;
#define KZ2_WS_D(f) o->f += x->f - (y ? y->f : 0)
    KZ2_WS_D(calls); KZ2_WS_D(same); KZ2_WS_D(redundant); KZ2_WS_D(skipped); KZ2_WS_D(bytes); KZ2_WS_D(bytes_full);
    KZ2_WS_D(mismatch); KZ2_WS_D(gaveup); KZ2_WS_D(state_hit);
    for (int r = 0; r < KZ2_WS_NREASON; r++) KZ2_WS_D(why[r]);
#undef KZ2_WS_D
}
static inline double kz2_ws_pct(uint64_t a, uint64_t b) { return b ? 100.0 * (double)a / (double)b : 0.0; }

/* Print one window (prev = the last window's totals) or the totals (prev NULL). tag: "t=10s" / "exit". */
static inline void kz2_ws_print(FILE* f, const char* tag, int mode, const kz2_ws_stats* cur, const kz2_ws_stats* prev)
{
    kz2_ws_cnt t; memset(&t, 0, sizeof t);
    kz2_ws_bcnt bt[3]; memset(bt, 0, sizeof bt);
    uint64_t cont = 0, untr = 0;
    for (int cs = 0; cs <= KZ2_WS_NCTX; cs++)
        for (int ts = 0; ts < KZ2_WS_NTHR; ts++) {
            for (int k = 0; k < KZ2_WS_NKEY; k++) kz2_ws_sum(cur, prev, cs, ts, k, &t);
            for (int p = 0; p < 3; p++) {
                const kz2_ws_bcnt* x = &cur->b[cs][ts][p];
                const kz2_ws_bcnt* y = prev ? &prev->b[cs][ts][p] : NULL;
                bt[p].blocks += x->blocks - (y ? y->blocks : 0); bt[p].same += x->same - (y ? y->same : 0);
                bt[p].partial += x->partial - (y ? y->partial : 0); bt[p].bytes += x->bytes - (y ? y->bytes : 0);
                bt[p].bytes_full += x->bytes_full - (y ? y->bytes_full : 0);
            }
        }
    for (int ts = 0; ts < KZ2_WS_NTHR; ts++) {
        cont += cur->contended[ts] - (prev ? prev->contended[ts] : 0);
        untr += cur->untracked[ts] - (prev ? prev->untracked[ts] : 0);
    }
    int nctx = 0;
    for (int i = 0; i < KZ2_WS_NCTX; i++) if (__atomic_load_n(&kz2_ws_slots[i].ctx_ea, __ATOMIC_ACQUIRE)) nctx++;
    fprintf(f, "[walk-state] %s mode %d calls %llu same %llu (%.1f%%) redundant %llu (%.1f%%) skipped %llu | bytes %llu"
            " of %llu (%.1f%% saved) | blocks head %llu same %llu class2 %llu same %llu partial %llu, block bytes %llu"
            " of %llu | cleared flush %llu flip %llu base %llu back %llu far %llu jump %llu nop %llu object %llu torn"
            " %llu contended %llu, other-writer hits %llu | mismatch %llu gaveup %llu contended-calls %llu untracked"
            " %llu | ctx %d threads %d\n",
            tag, mode, (unsigned long long)t.calls, (unsigned long long)t.same, kz2_ws_pct(t.same, t.calls),
            (unsigned long long)t.redundant, kz2_ws_pct(t.redundant, t.calls), (unsigned long long)t.skipped,
            (unsigned long long)t.bytes, (unsigned long long)t.bytes_full,
            t.bytes_full ? 100.0 - kz2_ws_pct(t.bytes, t.bytes_full) : 0.0,
            (unsigned long long)bt[1].blocks, (unsigned long long)bt[1].same, (unsigned long long)bt[2].blocks,
            (unsigned long long)bt[2].same, (unsigned long long)(bt[0].partial + bt[1].partial + bt[2].partial),
            (unsigned long long)(bt[1].bytes + bt[2].bytes), (unsigned long long)(bt[1].bytes_full + bt[2].bytes_full),
            (unsigned long long)t.why[KZ2_WS_R_FLUSH], (unsigned long long)t.why[KZ2_WS_R_FLIP],
            (unsigned long long)t.why[KZ2_WS_R_BASE], (unsigned long long)t.why[KZ2_WS_R_BACK],
            (unsigned long long)t.why[KZ2_WS_R_FAR], (unsigned long long)t.why[KZ2_WS_R_JUMP],
            (unsigned long long)t.why[KZ2_WS_R_NOP], (unsigned long long)t.why[KZ2_WS_R_OBJECT],
            (unsigned long long)t.why[KZ2_WS_R_TORN], (unsigned long long)t.why[KZ2_WS_R_POISON],
            (unsigned long long)t.state_hit, (unsigned long long)t.mismatch, (unsigned long long)t.gaveup,
            (unsigned long long)cont, (unsigned long long)untr, nctx, kz2_ws_nthr);
    /* one line per (context, thread, method) with calls in this window */
    for (int cs = 0; cs <= KZ2_WS_NCTX; cs++)
        for (int ts = 0; ts < KZ2_WS_NTHR; ts++)
            for (int k = 0; k < KZ2_WS_NKEY; k++) {
                kz2_ws_cnt o; memset(&o, 0, sizeof o);
                kz2_ws_sum(cur, prev, cs, ts, k, &o);
                if (!o.calls) continue;
                const uint32_t ea = cs < KZ2_WS_NCTX ? __atomic_load_n(&kz2_ws_slots[cs].ctx_ea, __ATOMIC_ACQUIRE) : 0;
                fprintf(f, "[walk-state]   %s ctx 0x%08X thread %s m 0x%04X%s calls %llu same %llu redundant %llu"
                        " skipped %llu jump %llu back %llu flush %llu flip %llu hits %llu bytes %llu of %llu\n",
                        tag, ea, kz2_ws_thr_name[ts][0] ? kz2_ws_thr_name[ts] : "?", kz2_ws_key_method[k],
                        k == KZ2_WS_OTHER ? "(other)" : k >= KZ2_WS_NFILT ? "(tracked)" : "",
                        (unsigned long long)o.calls, (unsigned long long)o.same, (unsigned long long)o.redundant,
                        (unsigned long long)o.skipped,
                        (unsigned long long)(o.why[KZ2_WS_R_JUMP] + o.why[KZ2_WS_R_NOP] + o.why[KZ2_WS_R_OBJECT] +
                                             o.why[KZ2_WS_R_TORN]),
                        (unsigned long long)o.why[KZ2_WS_R_BACK], (unsigned long long)o.why[KZ2_WS_R_FLUSH],
                        (unsigned long long)o.why[KZ2_WS_R_FLIP], (unsigned long long)o.state_hit,
                        (unsigned long long)o.bytes, (unsigned long long)o.bytes_full);
            }
}
