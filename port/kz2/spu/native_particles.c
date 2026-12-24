/* native_particles.c -- Particles.VertexJob (job_00cd7180, image 201) native code: the .bss clear (on by default,
 * KZ2_NATIVE_JOB_VJCLEAR=0 turns it off) and the memcpy (on by default since an earlier change, KZ2_NATIVE_JOB_VJCOPY=0 turns it off)
 * and the vertex emitter (on by default since an earlier change, KZ2_NATIVE_JOB_VJVERT=0 turns it off), and the same emitter
 * with its relight and packing in SSE (slot 81, an earlier change; on by default since an earlier change, KZ2_NATIVE_JOB_VJLIGHT=0
 * turns it off and slot 79 runs, KZ2_NATIVE_JOB_VJVERT=0 turns both forms off and the lifted emitter runs).
 *
 * The job's crt0 .bss clear, the first "continue at" gate (re/spu/native_gates.tsv column 7): the WWS job crt0 that
 * 26 of the 36 job images share zeroes its .bss at every job start (@0x406C r3 = start, @0x4070 r4 = end,
 * @0x4074 a compare and a branch to the loop, which branches back to @0x407C). VertexJob's .bss is LS 0x1B980-0x288B0 (53 040
 * bytes, 3315 quadwords: 6.6 % of the job's host samples in an earlier change's profile); the next largest is 1664 bytes. The
 * clear is no subroutine (the loop's exit is a branch to 0x407C, not a return), so its gate continues at 0x407C instead of
 * returning to r0.
 *
 *   @0x411C-0x4134: while r3 < r4 (unsigned), a zero quadword is stored at LS (r3 + r126) & 0x3FFF0 (r126 = the
 *   image's load offset), r3 grows by 16 in every lane, r6 = (r4 > r3) per lane and the loop repeats on the
 *   preferred word (r5 holds the zero); then a branch to 0x407C.
 *
 * The native code leaves everything as the loop does: the quadwords zeroed, r3 advanced by 16 per store in every lane,
 * r5 = 0, r6 = (r4 > r3, unsigned) per lane, and the gate line hops to 0x407C. It declines (the lifted loop runs) when
 * the preferred words are not start < end (the do-while's single store for start >= end, never reached from 0x4078)
 * or the range is larger than the local store. */
#include "kz2_native_jobs.h"

#include <string.h>

static int vj_bss_411C(spu_context* ctx)   // @0x0000411C (job_00cd7180)
{
    const uint32_t s = ctx->gpr[3]._u32[0], e = ctx->gpr[4]._u32[0];
    if (s >= e || e - s > SPU_LS_SIZE || e > 0xFFFF0000u) return 0;
    const uint32_t n = (e - s + 15) >> 4;   /* stores: the loop runs until r3 >= r4 (unsigned) */
    uint32_t a = (s + ctx->gpr[126]._u32[0]) & (SPU_LS_MASK & ~0xFu);
    uint32_t left = n * 16;
    while (left) {   /* the store address wraps at the end of the local store, as spu_ls_write128 masks it */
        const uint32_t chunk = left < SPU_LS_SIZE - a ? left : SPU_LS_SIZE - a;
        memset(ctx->ls + a, 0, chunk);
        left -= chunk;
        a = 0;
    }
    for (int k = 0; k < 4; k++) {
        ctx->gpr[3]._u32[k] += 16 * n;
        ctx->gpr[5]._u32[k] = 0;
        ctx->gpr[6]._u32[k] = ctx->gpr[4]._u32[k] > ctx->gpr[3]._u32[k] ? 0xFFFFFFFFu : 0u;
    }
    return 1;
}

/* the job's memcpy @0x7F00 (slot 78, KZ2_NATIVE_JOB_VJCOPY). Called from the main loop @0x525C and
 * @0x598C: r3 = destination, r4 = source, r5 = bytes (preferred words), returns r3 unchanged. The SPU code:
 *   n == 0: return.
 *   both 16-byte aligned (@0x7F40): whole quadwords, then the first n & 15 bytes of the next destination quadword
 *     from the source's (@0x8070: a byte-mask merge, the rest of that quadword kept).
 *   else (@0x7F70): the first destination quadword's bytes [d & 15, min(16, d & 15 + n)) from the source (shifted by
 *     a byte shift when s & 15 <= d & 15, else a byte shuffle of two source quadwords with the shift table at 0x8580 + 16 k: row k
 *     = bytes k..k+15), the other bytes kept (byte masks); then whole destination
 *     quadwords from source quadword pairs (shuffled by table row (source & 15)); the last partial one merged as above.
 * So the local store ends as memcpy(d, s, n) leaves it when the source quadwords it reads ([s & ~15, s + n + 31))
 * are not written by the copy, every address stays below the end of the local store (quadword loads and stores wrap: masked
 * 0x3FFF0) and n is the preferred word (compared unsigned). The native code declines otherwise. Scratch registers are
 * not reproduced (r3 is). An earlier change proved that nothing reads them: tools/spu/live_proof.py walks from both call
 * sites through the rest of the job, its calls into the job manager (API 0x1820/0x1818 through the table at LS
 * 0x1330, the command dispatcher, the SPURS kernel entries) and the job manager after the job returns, with the call
 * stack above 0x50F8 seeded; none of the 54 registers the SPU memcpy writes is read before it is written again
 * (the RE notes "An earlier change").
 * The pool (the shift table rows 0-15, LS 0x8580-0x8680) is checked: the lifted code reads it. */
static int vj_memcpy_7F00(spu_context* ctx)   // @0x00007F00 (job_00cd7180)
{
    const uint32_t d = ctx->gpr[3]._u32[0], s = ctx->gpr[4]._u32[0], n = ctx->gpr[5]._u32[0];
    if (!n) return 1;
    if ((uint64_t)d + n + 16 > SPU_LS_SIZE || (uint64_t)s + n + 32 > SPU_LS_SIZE) return 0;
    const uint32_t wlo = d & ~15u, whi = (d + n + 15) & ~15u, rlo = s & ~15u, rhi = s + n + 32;
    if (wlo < rhi && rlo < whi) return 0;   /* the copy would read what it wrote */
    memcpy(ctx->ls + d, ctx->ls + s, n);
    return 1;
}

/* VertexJob's vertex emitter @0x50F8-0x5A90 (slot 79, KZ2_NATIVE_JOB_VJVERT, on by default since
 * an earlier change, =0 off). Called from
 * the main loop @0x7014, 0x7534, 0x756C, 0x75A4 (four vertices per particle quad), argument registers:
 *   r3  the vertex format descriptor (LS address; word 2 of its quadword holds the format bits)
 *   r6  position (x, y, z)                     r7  normal / direction (x, y, z)
 *   r8  intensity (words 0-2) and alpha (3)    r9  two texture coordinates
 *   r10 LS address of a 4-byte attribute (the first word of its quadword is copied)
 *   r11 the vector of the packed attribute in the position quadword's last word
 * What it does (SPU order, which the native code keeps for every local-store access):
 *   1. prologue: r80-r90 and r0 saved at r1 - 0xB0 ... r1 + 0x10, the back chain at r1 - 0x110, r1 -= 272;
 *   2. when byte 12 of the quadword at [LS 0x84C0] + 0x9E0 is nonzero, the intensity is relit (@0x52C0): the
 *      direction through the 3x4 matrix at LS 0x8800, second-order spherical-harmonics terms with the coefficients
 *      at LS 0x1BA00-0x1BA80 (x^2 - y^2, 3 z^2 - 1), a hemisphere term clamped to [0, 1], and per the mode word at
 *      [0x84C0] + 0x9F0: 0 nothing more, 1 a distance falloff (@0x59A8: reciprocal square root and reciprocal estimates, refined, and a
 *      Newton step), else a trilinear lookup in an 8x8x8 float grid at LS 0x19B00 indexed by the position relative to
 *      LS 0x1BB40 scaled by 0x1BB50 (@0x5410, the lerp @0x48E0); then the result is scaled and clamped (@0x55E0,
 *      the refined estimate and a Newton step again) into the intensity used below;
 *   3. the vertex is built on the stack at r1 + 0x20: position x, y, z, then per format bit 0x200 a packed 11:11:10
 *      word of r11 (float to fixed point by 2^31, shifted by the amounts at LS 0x8470, merged under a mask), 0x20 the same packing of the
 *      direction, 0x10 the colour (intensity x3 and alpha clamped to [0, 1], times 255, converted to unsigned: four bytes), 0x400
 *      the 4-byte attribute, format & 7 == 1 two texture-coordinate bytes (times 255, converted to unsigned);
 *   4. it is appended to the 16 KB ring buffer (state at LS 0x27B80: buffer index, fill offset, EA, the two tags;
 *      buffers at LS 0x1FB80 + 16 KB index) with the job's memcpy; when a buffer fills (@0x58A0) it is put to main
 *      memory (MFC_Cmd 0x20 with its tag, interrupts disabled around the command as the SPU code does),
 *      the EA advances by 16 KB, the other buffer is waited for (MFC_WrTagMask = 1 << its tag, WrTagUpdate 2,
 *      RdTagStat) and the rest of the vertex is copied to its start;
 *   5. epilogue: r0 and r80-r90 reloaded from the stack, r1 restored.
 * Slot 79's native code computes every float with the runtime's own SPU helpers (spu_fm, spu_fma, spu_fcgt, spu_cflts,
 * spu_frsqest, spu_fi, ... on full quadwords, as the lifted code calls them), so each value has the lifted code's
 * bits; it reads the constants from the local store as the SPU code does (LS 0x8800-0x8890 and the 0x1BA00
 * coefficients are written by the job at run time) except the three word-rotate shuffle patterns at LS 0x8400-0x8430,
 * which it applies as word moves (the pool: their hash), and it does the other shuffles (splats, word and byte inserts with
 * the aligned stack pointer, the 11:11:10 merge) as the word and byte moves they select. It issues the same MFC channel writes and read with the
 * same values in the same order through spu_wrch / spu_rdch, and leaves int_enable as the SPU code leaves it.
 * Slot 81 is the same code with the relight (vjf_light_52C0, vjf_lerp_48E0), the packing (vjf_pack) and the
 * colour and texture-coordinate floats through native_simd.h's wrappers, which return the helpers' bits for every
 * input (tools/spu/test_vjlight.c); its gate on 0x50F8 comes before slot 79's, so with both on slot 81 runs and with
 * slot 81 toggled off slot 79 does (the same-run A/B compares the two forms). Slot 81's flags are VJLIGHT|VJVERT
 *: with slot 81 on by default, VJVERT=0 alone still means "the lifted emitter" (both gates off), VJLIGHT=0
 * means slot 79, and an explicit 1 of either turns slot 81 on (native_flags.h rule 2).
 * ASSUMPTION (bounded): an SPU interrupt that the lifted code could take at the hops after the two interrupt enables
 * (0x58F4, 0x5960) is taken at the gate's return instead: the SPU itself delivers interrupts asynchronously, so a
 * later point inside the same enabled window is a timing the hardware allows; the job's interrupt handler (WWS
 * list-stall notification) does not read this routine's state.
 * Registers: r0, r1, r80-r90 end as the epilogue leaves them (their values at the call); r3 is the last memcpy's
 * destination (full quadword); r2, r4-r79 are not written: tools/spu/live_proof.py shows that none of the registers
 * the SPU code writes (with 0x48E0 and 0x7F00) is read after the return at any of the four call sites
 * (the RE notes "An earlier change").
 * It declines (the lifted code runs) unless r1 is 16-byte aligned with the frame [r1 - 0x110, r1 + 0x20) inside
 * the local store and apart from the ring and its state [0x1FB80, 0x27BA0) (in play r1 = 0x1F630: the job's stack
 * ends just below the ring), and the ring state holds index 0 or 1 and a fill offset of at most 16 KB: then every
 * store of the routine lands in the frame or the ring, the ring copies meet neither the frame nor the state, and the
 * job's memcpy leaves the local store as memcpy does (slot 78's rule). The native code keeps the SPU order of every
 * load and store, so the frame may hold the routine's other inputs (in play r10 points into the caller's frame). */
#include "native_simd.h"

/* the runtime's channel entry points (the lifted code declares them the same way, spu_recomp.h) */
u128 spu_rdch(spu_context* ctx, uint32_t channel);
void spu_wrch(spu_context* ctx, uint32_t channel, u128 value);

#define VJ_RING 0x1FB80u
#define VJ_STATE 0x27B80u
#define SPL(x, k) sp((x)._u32[k])   /* splat word k */

static inline u128 L(const spu_context* c, uint32_t a) { return ldq(c->ls, a); }

/* x shuffled with the job's word-rotate patterns at LS 0x8400 / 0x8410 / 0x8420 (n = 1, 2, 3; the pool checks them):
 * word k of the result is word k + n of x */
static inline u128 rotw(u128 x, int n)
{
    u128 r;
    for (int k = 0; k < 4; k++) r._u32[k] = x._u32[(k + n) & 3];
    return r;
}

/* the word insert at r1 + 4 k with r1 16-byte aligned (the gate declines otherwise): x with word k = a's word 0 */
static inline u128 setw(u128 x, int k, uint32_t v)
{
    x._u32[k] = v;
    return x;
}

static inline void put_byte(spu_context* c, uint32_t a, u128 v)   /* the byte insert: byte a <- byte 3 of word 0 */
{
    c->ls[LSM(a)] = (uint8_t)v._u32[0];
}

static inline void put_word(spu_context* c, uint32_t a, u128 v)   /* the word insert: the word slot of a */
{
    uint8_t* q = c->ls + LSQ(a) + (a & 0xC);
    const uint32_t w = v._u32[0];
    q[0] = (uint8_t)(w >> 24); q[1] = (uint8_t)(w >> 16); q[2] = (uint8_t)(w >> 8); q[3] = (uint8_t)w;
}

/* @0x48E0: trilinear lerp of the eight corners r3 (z = 0: c000 c100 c010 c110 by word), r4 (z = 1) at the
 * fractions r5 = (fx, fy, fz) with 1 - f from LS 0x83F0 */
static u128 vj_lerp_48E0(const spu_context* c, u128 r3, u128 r4, u128 r5)   // @0x000048E0
{
    const u128 r33 = L(c, 0x83F0);
    const u128 r10 = SPL(r5, 0), r28 = SPL(r5, 2), r16 = SPL(r5, 1);
    const u128 r27 = spu_fs(r33, r5);
    const u128 r23 = spu_fm(r4, r28);
    const u128 r9 = SPL(r27, 0), r24 = SPL(r27, 2), r7 = SPL(r27, 1);
    const u128 r21 = spu_fma(r3, r24, r23);
    const u128 r11 = SPL(r21, 0), r17 = SPL(r21, 3), r15 = SPL(r21, 2), r13 = SPL(r21, 1);
    const u128 r14 = spu_fm(r17, r16), r6 = spu_fm(r15, r16);
    const u128 r12 = spu_fma(r13, r7, r14), r5b = spu_fma(r11, r7, r6);
    const u128 r4b = SPL(r12, 0), r3b = SPL(r5b, 0);
    const u128 r2 = spu_fm(r4b, r10);
    return spu_fma(r3b, r9, r2);
}

/* @0x52C0-0x567C: the relit intensity (r12 at 0x5170) */
static u128 vj_light_52C0(const spu_context* c, u128 r4, u128 a6, u128 a7, u128 a8, u128 r1)   // @0x000052C0
{
    const u128 r19 = sp(0x3F800000u), r87 = sp(0), zero = sp(0);
    const u128 r73 = SPL(a7, 0), r55 = SPL(a7, 1), r67 = SPL(a7, 2);
    const u128 r88 = spu_ai(r4, 16);
    const u128 r72 = spu_fm(L(c, 0x8800), r73);
    const u128 r52 = L(c, 0x1BA00), r51 = L(c, 0x1BA10), r45 = L(c, 0x1BA20), r60 = L(c, 0x1BA40);
    const u128 r66 = spu_fma(L(c, 0x8810), r55, r72);
    const u128 r37 = L(c, 0x1BA30), r30 = L(c, 0x1BA60), r58 = L(c, 0x1BB60);
    const u128 r24a = spu_fa(r52, r51);
    const u128 r50 = L(c, 0x1BA50), r70 = L(c, r88._u32[0] + 0x9F0), r26 = L(c, 0x8410);
    const u128 r57 = spu_fma(L(c, 0x8820), r67, r66);   /* the direction through the matrix */
    const u128 r17 = L(c, 0x1BA80), r59 = L(c, 0x1BA70), r23 = L(c, r4._u32[0] + 0x9F0);
    const u128 r69 = spu_fma(r30, sp(0xBF800000u), r24a);
    const u128 half = sp(0x3F000000u);
    const u128 r24 = L(c, 0x8400);
    const u128 r25 = spu_rotqbyi(r70, 8);
    const u128 r47 = spu_fm(r57, r58);
    const u128 r39 = SPL(r57, 0), r35 = SPL(r57, 1), r29 = SPL(r57, 2);
    const u128 r61 = spu_fs(r69, r17);
    const u128 r62 = SPL(r25, 0);
    const u128 r68 = spu_fcgt(r25, r87);
    const u128 r33 = spu_fm(r60, r39);
    const u128 r48 = rotw(r47, 1);
    const u128 r28 = spu_fm(r59, r39);
    const u128 r42 = rotw(r47, 2);
    const u128 r46 = spu_fma(r51, r35, r52);
    const u128 r27 = L(c, 0x84B0);
    const u128 r31 = spu_fm(r50, r35);
    const u128 r44 = spu_fm(r29, sp(0x40400000u));
    const u128 r41 = spu_fa(r47, r48);
    const u128 r43 = spu_fm(r35, r35);
    const u128 r56 = spu_fm(r61, r62);
    const u128 r38 = spu_fma(r45, r29, r46);
    const u128 r63 = spu_ceqi(r68, 0);
    const u128 r8 = spu_fms(r44, r29, r19);     /* 3 z^2 - 1 */
    const u128 r40 = spu_fa(r41, r42);
    const u128 r20 = spu_fsm(r63);
    const u128 r10 = spu_fms(r39, r39, r43);    /* x^2 - y^2 */
    const u128 r12 = spu_fma(r55, r56, r56);
    const u128 r34 = spu_fma(r37, r39, r38);
    const u128 r36 = SPL(r40, 0);
    const u128 r11 = spu_fma(r33, r35, r34);
    const u128 r15 = spu_fma(r36, half, half);
    const u128 r9 = spu_fma(r31, r29, r11);
    const u128 r14 = spu_selb(r15, r19, spu_fcgt(r15, r19));
    const u128 r16 = spu_fma(r30, r8, r9);
    u128 r85 = spu_selb(zero, r14, spu_fcgt(r14, zero));
    const u128 r13 = spu_fma(r28, r29, r16);
    u128 r82 = spu_fma(r17, r10, r13);
    r82 = spu_selb(spu_fa(r82, r12), r82, r20);
    if (r23._u32[0] != 0) {
        u128 r7;
        if (spu_ceqi(r23, 1)._u32[0] != 0) {   /* @0x59A8: distance falloff */
            const uint32_t p = r27._u32[0];
            const u128 r52b = L(c, p + 0x40), r50b = L(c, p + 0x30);
            const u128 r51b = spu_fsmbi(0xF), r43b = spu_fsmbi(0xFFF0);
            const u128 r37b = L(c, 0x8880);
            const u128 r53 = spu_rotqbyi(r23, 4);
            const u128 r49 = spu_selb(r52b, r19, r51b);
            const u128 r47b = spu_fs(r52b, r50b);
            const u128 r48b = spu_selb(r50b, r19, r51b);
            const u128 r7a = spu_fm(r53, sp(0x40800000u));
            const u128 r46b = spu_fa(r48b, r49);
            const u128 r44b = spu_fm(r47b, r47b);
            const u128 r12b = SPL(r7a, 0);
            const u128 r42b = spu_fm(r46b, half);
            const u128 r45b = rotw(r44b, 1), r40b = rotw(r44b, 2);
            const u128 r41b = spu_and(r42b, r43b);
            const u128 r39b = spu_fa(r44b, r45b);
            const u128 r36b = spu_fs(a6, r41b);
            const u128 r38b = spu_fa(r39b, r40b);
            const u128 r33b = spu_fm(r36b, r37b);
            const u128 r29b = SPL(r38b, 0);
            const u128 r34b = rotw(r33b, 1), r9b = rotw(r33b, 2);
            const u128 r28b = spu_fcgt(r29b, sp(0x00800000u));
            const u128 r35b = spu_frsqest(r29b);
            const u128 r32b = spu_fa(r33b, r34b);
            const u128 r14b = spu_fi(r29b, r35b);
            const u128 r15b = spu_fa(r32b, r9b);
            const u128 r11b = spu_fm(r14b, r14b);
            const u128 r31b = spu_fm(r14b, half);
            const u128 r4b = SPL(r15b, 0);
            const u128 r30b = spu_fnms(r29b, r11b, r19);
            const u128 r16b = spu_fma(r30b, r31b, r14b);
            const u128 r17b = spu_fm(r16b, r29b);
            const u128 r13b = spu_selb(zero, r17b, r28b);
            const u128 r10b = spu_frest(r13b);
            const u128 r3b = spu_fi(r13b, r10b);
            const u128 r6b = spu_fnms(r3b, r13b, r19);
            const u128 r5b = spu_fma(r6b, r3b, r3b);
            const u128 r2b = spu_fma(r5b, r12b, zero);
            const u128 r79 = spu_fm(r4b, r2b);
            const u128 r77 = spu_fma(r79, half, half);
            const u128 r23b = spu_selb(r77, r19, spu_fcgt(r77, r19));
            const u128 r18b = spu_selb(r23b, r87, spu_fcgt(r87, r23b));
            r7 = spu_fnms(r18b, r18b, r19);
        } else {   /* @0x5410: the 8x8x8 grid at LS 0x19B00, trilinear */
            const u128 r69g = spu_fm(spu_fs(a6, L(c, 0x1BB40)), L(c, 0x1BB50));
            const u128 ci = spu_cflts(r69g, 173);   /* lane-wise: lanes 0-2 are the splatted x, y, z of the SPU code */
            int32_t ix = (int32_t)ci._u32[0], iy = (int32_t)ci._u32[1], iz = (int32_t)ci._u32[2];
            ix = ix > 7 ? 7 : ix; iy = iy > 7 ? 7 : iy; iz = iz > 7 ? 7 : iz;   /* clamp to 7 */
            ix = ix > -1 ? ix : 0; iy = iy > -1 ? iy : 0; iz = iz > -1 ? iz : 0;   /* clamp to 0 */
            const uint32_t i0 = (uint32_t)(ix + 8 * (iy + 8 * iz));
            const uint32_t dx = ix != 7, dy = iy != 7 ? 8 : 0, dz = iz != 7 ? 64 : 0;   /* the far corner, clamped */
            const uint8_t* ls = c->ls;
#define G(i) rdw(ls, 0x19B00u + 4u * (i))   /* the word at that byte address */
            u128 r3c, r4c;
            r3c._u32[0] = G(i0); r3c._u32[1] = G(i0 + dx); r3c._u32[2] = G(i0 + dy); r3c._u32[3] = G(i0 + dx + dy);
            r4c._u32[0] = G(i0 + dz); r4c._u32[1] = G(i0 + dx + dz); r4c._u32[2] = G(i0 + dy + dz);
            r4c._u32[3] = G(i0 + dx + dy + dz);
#undef G
            u128 fi;   /* the indices as floats (lanes 0-2), lane 3 = 0 */
            {
                u128 ii;
                ii._u32[0] = (uint32_t)ix; ii._u32[1] = (uint32_t)iy; ii._u32[2] = (uint32_t)iz; ii._u32[3] = 0;
                fi = spu_csflt(ii, 155);
                fi._u32[3] = 0;
            }
            const u128 r5f = spu_fs(r69g, fi);   /* the fractions */
            const u128 g = vj_lerp_48E0(c, r3c, r4c, r5f);
            const u128 one = sp(0x3F800000u);
            r7 = spu_fs(one, g);
            if (spu_fcgt(r87, r7)._u32[0] != 0) r7 = r87;   /* @0x5A84 */
            else r7 = spu_selb(r7, one, spu_fcgt(r7, one));
        }
        /* @0x55BC */
        const u128 r58 = spu_fma(r85, sp(0x3F4CCCCCu), sp(0x3E4CCCCCu));
        r85 = spu_fm(r58, SPL(r7, 0));
    }
    /* @0x55E0 */
    const u128 r12ae = spu_fm(a8, a8);
    const u128 r37e = L(c, r88._u32[0] + 0x9F0);
    const u128 r3e = spu_fma(L(c, 0x8890), r85, r82);
    const u128 r33e = spu_fm(r3e, L(c, 0x8450));
    const u128 r28e = SPL(r37e, 1);
    const u128 r34e = rotw(r33e, 1), r32e = rotw(r33e, 2), r4ce = rotw(r33e, 3);
    const u128 r6e = spu_fa(spu_fa(spu_fa(r33e, r34e), r32e), r4ce);
    const u128 r17ce = SPL(r6e, 0);
    const u128 r10ce = spu_fma(spu_fs(r3e, r17ce), r28e, r17ce);
    const u128 r13ce = spu_selb(zero, r10ce, spu_fcgt(r10ce, zero));
    const u128 r74e = spu_fm(spu_fm(r13ce, r13ce), r12ae);
    const u128 r88ce = spu_fcgt(r74e, sp(0x00800000u));
    const u128 r76e = spu_fi(r74e, spu_frsqest(r74e));
    const u128 r23ce = spu_fm(r76e, r76e), r22e = spu_fm(r76e, half);
    const u128 r75e = spu_fnms(r74e, r23ce, r19);
    const u128 r73e = spu_fma(r75e, r22e, r76e);
    return spu_selb(zero, spu_fm(r73e, r74e), r88ce);
}

/* the relight in SSE (slot 81, KZ2_NATIVE_JOB_VJLIGHT, on by default since an earlier change). The same steps as vj_lerp_48E0 and
 * vj_light_52C0 above, in the same order, each helper call replaced by native_simd.h's wrapper of it (fm_, fa_, fs_,
 * fma_, fms_, fnms_, fcgt_: the helper's own SSE fast path inline, the helper itself for any vector it treats
 * specially, so every lane has the helper's bits) and the refined reciprocal square root estimate by rsq_ (an earlier change's sk_rsq, equal to
 * the helpers on all 2^32 inputs). A select with a full-lane mask (a float compare, a constant lane mask or a word mask
 * spread to lanes) is blendv/and; the splats and word rotates are shuffles. The refined reciprocal (the falloff mode)
 * and the grid's float/integer conversions stay the helpers.
 * Host (the recorded relit calls, one core): about 61 -> 44 ns per relight (tools/spu/test_vjlight.c rec):
 * the relight is a chain of dependent float steps, so the saving is the helpers' call and conversion overhead. */
static inline __m128 LF(const spu_context* c, uint32_t a) { return F(ldq(c->ls, a)); }
static inline __m128 vsel(__m128 a, __m128 b, __m128 m) { return _mm_blendv_ps(a, b, m); }   /* select, m full lanes */
#define VSPL(x, k) _mm_shuffle_ps((x), (x), (k) * 0x55)
#define VROT(x, n) _mm_shuffle_ps((x), (x), _MM_SHUFFLE(((n) + 3) & 3, ((n) + 2) & 3, ((n) + 1) & 3, (n) & 3))
static inline uint32_t w0(__m128 x) { return (uint32_t)_mm_cvtsi128_si32(_mm_castps_si128(x)); }

static inline __m128 vjf_lerp_48E0(const spu_context* c, __m128 r3, __m128 r4, __m128 r5)   // @0x000048E0
{
    const __m128 r33 = LF(c, 0x83F0);
    const __m128 r10 = VSPL(r5, 0), r28 = VSPL(r5, 2), r16 = VSPL(r5, 1);
    const __m128 r27 = fs_(r33, r5);
    const __m128 r23 = fm_(r4, r28);
    const __m128 r9 = VSPL(r27, 0), r24 = VSPL(r27, 2), r7 = VSPL(r27, 1);
    const __m128 r21 = fma_(r3, r24, r23);
    const __m128 r11 = VSPL(r21, 0), r17 = VSPL(r21, 3), r15 = VSPL(r21, 2), r13 = VSPL(r21, 1);
    const __m128 r14 = fm_(r17, r16), r6 = fm_(r15, r16);
    const __m128 r12 = fma_(r13, r7, r14), r5b = fma_(r11, r7, r6);
    const __m128 r4b = VSPL(r12, 0), r3b = VSPL(r5b, 0);
    const __m128 r2 = fm_(r4b, r10);
    return fma_(r3b, r9, r2);
}

static u128 vjf_light_52C0(const spu_context* c, u128 r4u, u128 a6u, u128 a7u, u128 a8u)   // @0x000052C0
{
    const __m128 a6 = F(a6u), a7 = F(a7u), a8 = F(a8u);
    const uint32_t r4w = r4u._u32[0], r88w = r4w + 16;   /* r88 = r4 + 16 */
    const __m128 r19 = fbits(0x3F800000u), r87 = _mm_setzero_ps(), zero = _mm_setzero_ps();
    const __m128 r73 = VSPL(a7, 0), r55 = VSPL(a7, 1), r67 = VSPL(a7, 2);
    const __m128 r72 = fm_(LF(c, 0x8800), r73);
    const __m128 r52 = LF(c, 0x1BA00), r51 = LF(c, 0x1BA10), r45 = LF(c, 0x1BA20), r60 = LF(c, 0x1BA40);
    const __m128 r66 = fma_(LF(c, 0x8810), r55, r72);
    const __m128 r37 = LF(c, 0x1BA30), r30 = LF(c, 0x1BA60), r58 = LF(c, 0x1BB60);
    const __m128 r24a = fa_(r52, r51);
    const __m128 r50 = LF(c, 0x1BA50), r70 = LF(c, r88w + 0x9F0);
    const __m128 r57 = fma_(LF(c, 0x8820), r67, r66);   /* the direction through the matrix */
    const __m128 r17 = LF(c, 0x1BA80), r59 = LF(c, 0x1BA70);
    const u128 r23 = ldq(c->ls, r4w + 0x9F0);
    const __m128 r69 = fma_(r30, fbits(0xBF800000u), r24a);
    const __m128 half = fbits(0x3F000000u);
    const u128 r27 = ldq(c->ls, 0x84B0);
    const __m128 r25 = VROT(r70, 2);   /* rotate by two words */
    const __m128 r47 = fm_(r57, r58);
    const __m128 r39 = VSPL(r57, 0), r35 = VSPL(r57, 1), r29 = VSPL(r57, 2);
    const __m128 r61 = fs_(r69, r17);
    const __m128 r62 = VSPL(r25, 0);
    const __m128 r68 = fcgt_(r25, r87);
    const __m128 r33 = fm_(r60, r39);
    const __m128 r48 = VROT(r47, 1);
    const __m128 r28 = fm_(r59, r39);
    const __m128 r42 = VROT(r47, 2);
    const __m128 r46 = fma_(r51, r35, r52);
    const __m128 r31 = fm_(r50, r35);
    const __m128 r44 = fm_(r29, fbits(0x40400000u));
    const __m128 r41 = fa_(r47, r48);
    const __m128 r43 = fm_(r35, r35);
    const __m128 r56 = fm_(r61, r62);
    const __m128 r38 = fma_(r45, r29, r46);
    /* r20: every lane = (word 0 of r68 == 0) */
    const __m128 r20 = w0(r68) == 0 ? _mm_castsi128_ps(_mm_set1_epi32(-1)) : zero;
    const __m128 r8 = fms_(r44, r29, r19);     /* 3 z^2 - 1 */
    const __m128 r40 = fa_(r41, r42);
    const __m128 r10 = fms_(r39, r39, r43);    /* x^2 - y^2 */
    const __m128 r12 = fma_(r55, r56, r56);
    const __m128 r34 = fma_(r37, r39, r38);
    const __m128 r36 = VSPL(r40, 0);
    const __m128 r11 = fma_(r33, r35, r34);
    const __m128 r15 = fma_(r36, half, half);
    const __m128 r9 = fma_(r31, r29, r11);
    const __m128 r14 = vsel(r15, r19, fcgt_(r15, r19));
    const __m128 r16 = fma_(r30, r8, r9);
    __m128 r85 = vsel(zero, r14, fcgt_(r14, zero));
    const __m128 r13 = fma_(r28, r29, r16);
    __m128 r82 = fma_(r17, r10, r13);
    r82 = vsel(fa_(r82, r12), r82, r20);
    if (r23._u32[0] != 0) {
        __m128 r7;
        if (r23._u32[0] == 1) {   /* @0x59A8: distance falloff */
            const uint32_t p = r27._u32[0];
            const __m128 r52b = LF(c, p + 0x40), r50b = LF(c, p + 0x30);
            const __m128 r51b = _mm_castsi128_ps(_mm_setr_epi32(0, 0, 0, -1));      /* lane 3 */
            const __m128 r43b = _mm_castsi128_ps(_mm_setr_epi32(-1, -1, -1, 0));    /* lanes 0-2 */
            const __m128 r37b = LF(c, 0x8880);
            const __m128 r53 = VROT(F(r23), 1);   /* rotate by one word */
            const __m128 r49 = vsel(r52b, r19, r51b);
            const __m128 r47b = fs_(r52b, r50b);
            const __m128 r48b = vsel(r50b, r19, r51b);
            const __m128 r7a = fm_(r53, fbits(0x40800000u));
            const __m128 r46b = fa_(r48b, r49);
            const __m128 r44b = fm_(r47b, r47b);
            const __m128 r12b = VSPL(r7a, 0);
            const __m128 r42b = fm_(r46b, half);
            const __m128 r45b = VROT(r44b, 1), r40b = VROT(r44b, 2);
            const __m128 r41b = _mm_and_ps(r42b, r43b);
            const __m128 r39b = fa_(r44b, r45b);
            const __m128 r36b = fs_(a6, r41b);
            const __m128 r38b = fa_(r39b, r40b);
            const __m128 r33b = fm_(r36b, r37b);
            const __m128 r29b = VSPL(r38b, 0);
            const __m128 r34b = VROT(r33b, 1), r9b = VROT(r33b, 2);
            const __m128 r28b = fcgt_(r29b, fbits(0x00800000u));
            const __m128 r14b = rsq_(r29b);   /* the refined reciprocal square root estimate */
            const __m128 r32b = fa_(r33b, r34b);
            const __m128 r15b = fa_(r32b, r9b);
            const __m128 r11b = fm_(r14b, r14b);
            const __m128 r31b = fm_(r14b, half);
            const __m128 r4b = VSPL(r15b, 0);
            const __m128 r30b = fnms_(r29b, r11b, r19);
            const __m128 r16b = fma_(r30b, r31b, r14b);
            const __m128 r17b = fm_(r16b, r29b);
            const __m128 r13b = vsel(zero, r17b, r28b);
            const u128 r13u = U(r13b);
            const __m128 r3b = F(spu_fi(r13u, spu_frest(r13u)));
            const __m128 r6b = fnms_(r3b, r13b, r19);
            const __m128 r5b = fma_(r6b, r3b, r3b);
            const __m128 r2b = fma_(r5b, r12b, zero);
            const __m128 r79 = fm_(r4b, r2b);
            const __m128 r77 = fma_(r79, half, half);
            const __m128 r23b = vsel(r77, r19, fcgt_(r77, r19));
            const __m128 r18b = vsel(r23b, r87, fcgt_(r87, r23b));
            r7 = fnms_(r18b, r18b, r19);
        } else {   /* @0x5410: the 8x8x8 grid at LS 0x19B00, trilinear */
            const __m128 r69g = fm_(fs_(a6, LF(c, 0x1BB40)), LF(c, 0x1BB50));
            const u128 ci = spu_cflts(U(r69g), 173);   /* lane-wise: lanes 0-2 are the splatted x, y, z of the SPU code */
            int32_t ix = (int32_t)ci._u32[0], iy = (int32_t)ci._u32[1], iz = (int32_t)ci._u32[2];
            ix = ix > 7 ? 7 : ix; iy = iy > 7 ? 7 : iy; iz = iz > 7 ? 7 : iz;   /* clamp to 7 */
            ix = ix > -1 ? ix : 0; iy = iy > -1 ? iy : 0; iz = iz > -1 ? iz : 0;   /* clamp to 0 */
            const uint32_t i0 = (uint32_t)(ix + 8 * (iy + 8 * iz));
            const uint32_t dx = ix != 7, dy = iy != 7 ? 8 : 0, dz = iz != 7 ? 64 : 0;   /* the far corner, clamped */
            const uint8_t* ls = c->ls;
#define G(i) ((int)rdw(ls, 0x19B00u + 4u * (i)))   /* the word at that byte address */
            const __m128 r3c = _mm_castsi128_ps(_mm_setr_epi32(G(i0), G(i0 + dx), G(i0 + dy), G(i0 + dx + dy)));
            const __m128 r4c = _mm_castsi128_ps(_mm_setr_epi32(G(i0 + dz), G(i0 + dx + dz), G(i0 + dy + dz),
                                                               G(i0 + dx + dy + dz)));
#undef G
            u128 fi;   /* the indices as floats (lanes 0-2), lane 3 = 0 */
            {
                u128 ii;
                ii._u32[0] = (uint32_t)ix; ii._u32[1] = (uint32_t)iy; ii._u32[2] = (uint32_t)iz; ii._u32[3] = 0;
                fi = spu_csflt(ii, 155);
                fi._u32[3] = 0;
            }
            const __m128 r5f = fs_(r69g, F(fi));   /* the fractions */
            const __m128 g = vjf_lerp_48E0(c, r3c, r4c, r5f);
            const __m128 one = fbits(0x3F800000u);
            r7 = fs_(one, g);
            if (w0(fcgt_(r87, r7)) != 0) r7 = r87;   /* @0x5A84 */
            else r7 = vsel(r7, one, fcgt_(r7, one));
        }
        /* @0x55BC */
        const __m128 r58b = fma_(r85, fbits(0x3F4CCCCCu), fbits(0x3E4CCCCCu));
        r85 = fm_(r58b, VSPL(r7, 0));
    }
    /* @0x55E0 */
    const __m128 r12ae = fm_(a8, a8);
    const __m128 r37e = LF(c, r88w + 0x9F0);
    const __m128 r3e = fma_(LF(c, 0x8890), r85, r82);
    const __m128 r33e = fm_(r3e, LF(c, 0x8450));
    const __m128 r28e = VSPL(r37e, 1);
    const __m128 r34e = VROT(r33e, 1), r32e = VROT(r33e, 2), r4ce = VROT(r33e, 3);
    const __m128 r6e = fa_(fa_(fa_(r33e, r34e), r32e), r4ce);
    const __m128 r17ce = VSPL(r6e, 0);
    const __m128 r10ce = fma_(fs_(r3e, r17ce), r28e, r17ce);
    const __m128 r13ce = vsel(zero, r10ce, fcgt_(r10ce, zero));
    const __m128 r74e = fm_(fm_(r13ce, r13ce), r12ae);
    const __m128 r88ce = fcgt_(r74e, fbits(0x00800000u));
    const __m128 r76e = rsq_(r74e);
    const __m128 r23ce = fm_(r76e, r76e), r22e = fm_(r76e, half);
    const __m128 r75e = fnms_(r74e, r23ce, r19);
    const __m128 r73e = fma_(r75e, r22e, r76e);
    return U(vsel(zero, fm_(r73e, r74e), r88ce));
}

/* @0x5850 / @0x57F8: the 11:11:10 packing (float to fixed point by 2^31, shifted by the amounts at LS 0x8470, two shuffles, a masked merge) */
static inline u128 vj_pack(const spu_context* c, u128 v)
{
    const u128 r62 = spu_rotm(spu_cflts(spu_fm(v, L(c, 0x8460)), 142), L(c, 0x8470));
    /* the two shuffles and the masked merge: word 0 only is stored */
    const uint32_t lo = (r62._u32[2] & 0xFFFF0000u) | (r62._u32[0] & 0xFFFFu);
    return sp((lo & ~0x003FF800u) | (r62._u32[1] & 0x003FF800u));
}

/* vj_pack with fm_ and cflts142_ (each lane-wise with the helpers' bits) */
static inline u128 vjf_pack(const spu_context* c, u128 v)
{
    const u128 r62 = spu_rotm(cflts142_(fm_(F(v), LF(c, 0x8460))), L(c, 0x8470));
    const uint32_t lo = (r62._u32[2] & 0xFFFF0000u) | (r62._u32[0] & 0xFFFFu);
    return sp((lo & ~0x003FF800u) | (r62._u32[1] & 0x003FF800u));
}

/* fast = 1 (slot 81): the relight through vjf_light_52C0 and the packing, colour and texture-coordinate floats through
 * native_simd.h's wrappers; 0 (slot 79): every float through the helpers */
static inline __attribute__((always_inline)) int vj_vertex_impl(spu_context* ctx, const int fast)   // @0x000050F8
{
    spu_context* const c = ctx;
    const uint32_t sp1 = c->gpr[1]._u32[0];
    /* the frame [r1 - 0x110, r1 + 0x20) inside the local store and apart from the ring and its state (the game's
     * stack sits just below the ring: r1 = 0x1F630) */
    if ((sp1 & 15) || sp1 < 0x110u || sp1 > SPU_LS_SIZE - 0x20u ||
        (sp1 - 0x110u < VJ_STATE + 0x20u && VJ_RING < sp1 + 0x20u)) return 0;
    {
        const u128 st = L(c, VJ_STATE);
        if (st._u32[0] > 1 || st._u32[1] > 0x4000u) return 0;
    }
    const u128 a3 = c->gpr[3], a6 = c->gpr[6], a7 = c->gpr[7], a8 = c->gpr[8], a9 = c->gpr[9], a10 = c->gpr[10],
               a11 = c->gpr[11];
    const u128 r4 = L(c, 0x84C0);
    /* @0x5104-0x5158: the prologue's stores, in order */
    static const struct { int r; int off; } save[] = {
        {80, -0x10}, {81, -0x20}, {83, -0x40}, {84, -0x50}, {86, -0x70}, {89, -0xA0}, {90, -0xB0}, {0, 0x10},
        {82, -0x30}, {85, -0x60}, {87, -0x80}, {88, -0x90}, {1, -0x110},
    };
    for (unsigned i = 0; i < sizeof save / sizeof save[0]; i++) stq(c->ls, sp1 + save[i].off, c->gpr[save[i].r]);
    const u128 r1 = spu_ai(c->gpr[1], -272);
    const uint32_t f = r1._u32[0];
    u128 r12 = a8;
    {
        /* relight when byte 12 of the quadword is nonzero */
        if (c->ls[LSQ(r4._u32[0] + 0x9E0) + 12] != 0)
            r12 = fast ? vjf_light_52C0(c, r4, a6, a7, a8) : vj_light_52C0(c, r4, a6, a7, a8, r1);
    }
    /* @0x5170: the position and the format bits */
    const u128 one = sp(0x3F800000u), zero = sp(0);
    u128 q = L(c, f + 0x20);
    q._u32[0] = a6._u32[0];
    q._u32[1] = a6._u32[1];
    q._u32[2] = a6._u32[2];
    const u128 r19 = q;
    const u128 r16 = spu_rotqbyi(L(c, a3._u32[0]), 8);
    u128 r9;
    if (fast) {   /* clamp_ = the compare-and-select pairs; the lane 3 select = word 3 from the splatted a8 word 3 */
        r9 = setw(U(clamp_(F(r12), F(one))), 3, a8._u32[3]);
    } else {
        const u128 r47 = spu_selb(r12, one, spu_fcgt(r12, one));
        const u128 r81 = spu_selb(zero, r47, spu_fcgt(r47, zero));
        r9 = spu_selb(r81, SPL(a8, 3), spu_fsmbi(0xF));
    }
    stq(c->ls, f + 0x20, r19);
    uint32_t r15 = f + 44;
    if (spu_and(r16, sp(512))._u32[0]) {   /* @0x5850: r11 packed into the position quadword's last word */
        stq(c->ls, f + 0x20, setw(r19, 3, (fast ? vjf_pack(c, a11) : vj_pack(c, a11))._u32[0]));
        r15 = f + 48;
    }
    if (spu_andi(r16, 32)._u32[0]) {   /* @0x57F8: the direction packed */
        put_word(c, r15, fast ? vjf_pack(c, a7) : vj_pack(c, a7));
        r15 += 4;
    }
    if (spu_andi(r16, 16)._u32[0]) {   /* @0x5748: the colour bytes, stored in the order 2, 1, 0, 3 */
        u128 b0, b1, b2, b3;
        if (fast) {   /* clamp_ is the compare-and-select pair twice; cfltu_ is lane-wise, so one call gives the four bytes */
            const __m128i b = cfltu_(fm_(clamp_(F(r9), F(one)), fbits(0x437F0000u)), 173);
            b0 = sp((uint32_t)_mm_cvtsi128_si32(b)); b1 = sp((uint32_t)_mm_extract_epi32(b, 1));
            b2 = sp((uint32_t)_mm_extract_epi32(b, 2)); b3 = sp((uint32_t)_mm_extract_epi32(b, 3));
        } else {
            const u128 m = spu_selb(r9, one, spu_fcgt(r9, one));
            const u128 r5 = spu_fm(spu_selb(zero, m, spu_fcgt(m, zero)), sp(0x437F0000u));
            b0 = spu_cfltu(SPL(r5, 0), 173); b1 = spu_cfltu(SPL(r5, 1), 173); b2 = spu_cfltu(SPL(r5, 2), 173);
            b3 = spu_cfltu(SPL(r5, 3), 173);
        }
        put_byte(c, r15 + 2, b2);
        put_byte(c, r15 + 1, b1);
        put_byte(c, r15, b0);
        put_byte(c, r15 + 3, b3);
        r15 += 4;
    }
    if (spu_and(r16, sp(1024))._u32[0]) {   /* @0x5680: the first word of r10's quadword, byte by byte */
        const uint8_t* s = c->ls + LSQ(a10._u32[0]);
        const uint8_t s0 = s[0], s1 = s[1], s2 = s[2], s3 = s[3];
        c->ls[LSM(r15)] = s0;
        c->ls[LSM(r15 + 1)] = s1;
        c->ls[LSM(r15 + 2)] = s2;
        c->ls[LSM(r15 + 3)] = s3;
        r15 += 4;
    }
    if (spu_ceqi(spu_andi(r16, 7), 1)._u32[0]) {   /* @0x56F8: two texture-coordinate bytes (no clamp) */
        const u128 t255 = sp(0x437F0000u);
        u128 r65, r61;
        if (fast) {   /* lanes 0 and 1 of a9 (lane-wise: the splats' bits) */
            const __m128 a9f = F(a9);
            const __m128i t = cfltu_(fm_(_mm_unpacklo_ps(a9f, a9f), F(t255)), 173);
            r65 = sp((uint32_t)_mm_cvtsi128_si32(t));
            r61 = sp((uint32_t)_mm_extract_epi32(t, 2));
        } else {
            r65 = spu_cfltu(spu_fm(SPL(a9, 0), t255), 173);
            r61 = spu_cfltu(spu_fm(SPL(a9, 1), t255), 173);
        }
        put_byte(c, r15, r65);
        put_byte(c, r15 + 1, r61);   /* at r15 + r10, r10 = format & 7 = 1 */
        r15 += 2;
    }
    /* @0x5210: append to the ring */
    const u128 r87 = sp(0x4000u), r83 = sp(VJ_RING), r85 = sp(VJ_STATE);
    const u128 r4s = spu_ai(r1, 32);
    const u128 r82 = spu_sf(r4s, spu_ai(r1, (int)(r15 - f)));   /* r15 is r1 + offset in every lane */
    const u128 r73 = L(c, VJ_STATE);
    const u128 r88 = spu_rotqbyi(r73, 4);
    const u128 r25 = spu_sf(r88, r87);
    const u128 r3 = spu_a(spu_a(spu_shli(r73, 14), r83), r88);
    const u128 r81b = spu_selb(r82, r25, spu_clgt(r82, r25));
    u128 r3out = r3;
    memmove(c->ls + r3._u32[0], c->ls + r4s._u32[0], r81b._u32[0]);   /* @0x525C the job's memcpy (slot 78's rule) */
    {
        const u128 r67 = L(c, VJ_STATE);
        const u128 r8 = spu_a(r81b, spu_rotqbyi(r67, 4));
        const u128 r5 = setw(r67, 1, r8._u32[0]);
        stq(c->ls, VJ_STATE, r5);
        if (spu_ceq(r8, r87)._u32[0]) {   /* @0x58A0: the buffer is full: put it, wait for the other one */
            const u128 r46 = spu_a(spu_shli(r5, 2), r85);
            const u128 r39 = spu_rotqby(L(c, r46._u32[0] + 12), spu_ai(r46, 12));
            c->int_enable = 0;   /* interrupts disabled */
            spu_wrch(c, MFC_LSA, spu_a(spu_shli(r5, 14), r83));
            spu_wrch(c, MFC_EAL, spu_rotqbyi(r5, 8));
            spu_wrch(c, MFC_Size, r8);
            spu_wrch(c, MFC_TagID, r39);
            spu_wrch(c, MFC_Cmd, sp(32));
            c->int_enable = 1;   /* interrupts enabled */
            const u128 r11 = L(c, VJ_STATE);
            const u128 r34 = setw(r11, 2, r11._u32[2] + r8._u32[0]);
            const u128 r33 = spu_andi(spu_ai(r34, 1), 1);
            const u128 r30 = spu_a(spu_shli(r33, 2), r85);
            const u128 r31 = setw(setw(r34, 0, r33._u32[0]), 1, 0);
            stq(c->ls, VJ_STATE, r31);
            const u128 r28 = spu_rotqby(L(c, r30._u32[0] + 12), spu_ai(r30, 12));
            const u128 r20 = spu_shl(sp(1), r28);
            c->int_enable = 0;   /* interrupts disabled */
            spu_wrch(c, MFC_WrTagMask, r20);
            spu_wrch(c, MFC_WrTagUpdate, sp(2));
            (void)spu_rdch(c, MFC_RdTagStat);
            c->int_enable = 1;   /* interrupts enabled */
            const u128 r77 = L(c, VJ_STATE);
            const u128 r80 = spu_sf(r81b, r82);
            const u128 r4b = spu_a(r4s, r81b);
            r3out = spu_a(spu_a(spu_shli(r77, 14), r83), spu_rotqbyi(r77, 4));
            memmove(c->ls + r3out._u32[0], c->ls + r4b._u32[0], r80._u32[0]);   /* @0x598C */
            const u128 r23 = L(c, VJ_STATE);
            stq(c->ls, VJ_STATE, setw(r23, 1, r80._u32[0] + r23._u32[1]));
        }
    }
    /* @0x5280: the epilogue reloads r0 and r80-r90 from the save area [r1 - 0xB0, r1 + 0x20), which nothing wrote
     * after the prologue (the vertex lies at [r1 - 0xF0, r1 - 0xD2), the copies go to the ring): they end as they
     * came in, so the native code leaves them; r1 + 272 - 272 = r1 in every lane */
    c->gpr[3] = r3out;
    return 1;
}

static int vj_vertex_50F8(spu_context* ctx) { return vj_vertex_impl(ctx, 0); }   // @0x000050F8 (job_00cd7180)
/* slot 81: the same emitter with the relight in SSE */
static int vj_vertex_light(spu_context* ctx) { return vj_vertex_impl(ctx, 1); }   // @0x000050F8 (job_00cd7180)

/* the main loop's block @0x6918-0x6C1C (slot 85, KZ2_NATIVE_JOB_VJNORM, a "continue at" gate to 0x6C1C;
 * off by default). Entered from 0x6614 (a branch on r3) once per particle quad: r89 is the particle's position, r42 and
 * r39-r41 four corner positions, r90 the quad's four texture coordinates, r82 the centre, r93 the emitter state
 * (word 2 of [r93 + 0x9E0] a blend factor), r1 the stack frame. It
 *   - writes the four corner (u, v, 0, 0) quadwords at r1 + 0xC0..0xF0: (t0, t1), (t2, t1), (t2, t3), (t0, t3), each
 *     word inserted into the old quadword and words 2, 3 cleared the same way;
 *   - normalises the four corner directions (corner - position: squared length summed in word 0 by the rotations at LS
 *     0x8400/0x8410, a refined reciprocal square root estimate and one Newton step with 0.5 and 1.0), masks word 3, subtracts the
 *     centre, blends with the factor back towards it ((d - c) f + c, fused), normalises again and stores the four normals
 *     at r1 + 0x80..0xB0;
 *   - and r23 = ([LS 0x1B980] > 0, signed, per lane), which the code after the block tests.
 * The native code runs the block's 190 instructions in program order on host registers (native_simd.h's wrappers for
 * the float operations, the runtime's own helpers for the reciprocal square root estimate and its refinement, the shuffles, the word
 * inserts and the lane masks), keeps the loads and
 * stores in their order (r1 + 0x80..0xF0 and r93 + 0x9E0 are not assumed apart) and writes back the final value of
 * every one of the 84 registers the block writes, so the state at 0x6C1C is the lifted one with no liveness proof.
 * The lifted function was 6 800 x86 instructions (every operand through ctx->gpr); spu 33's profile put it at 7.8 % of
 * VertexJob's samples. */
#define V(n) ctx->gpr[n]
#define FM(a, b) U(fm_(F(a), F(b)))
#define FA(a, b) U(fa_(F(a), F(b)))
#define FS(a, b) U(fs_(F(a), F(b)))
#define FMA(a, b, c) U(fma_(F(a), F(b), F(c)))
#define FNMS(a, b, c) U(fnms_(F(a), F(b), F(c)))
static int vj_norm_6918(spu_context* ctx)   // @0x00006918 (job_00cd7180), continues at 0x6C1C
{
    uint8_t* const ls = ctx->ls;
    const u128 r1 = V(1), r39 = V(39), r40 = V(40), r41 = V(41), r42 = V(42), r82 = V(82), r89 = V(89), r93 = V(93);
    const uint32_t sp = r1._u32[0], st = r93._u32[0] + 0x9E0u;
    u128 r2, r3, r4, r5, r6, r7, r8, r9, r10, r11, r12, r13, r14, r15, r16, r17, r18, r19, r20, r21, r22, r23, r24, r25,
        r26, r27, r28, r29, r30, r31, r32, r33, r34, r35, r36, r37, r38, r43, r44, r45, r46, r47, r48, r49, r50, r51, r52,
        r53, r54, r55, r56, r57, r58, r59, r60, r61, r62, r63, r64, r65, r66, r67, r68, r69, r70, r71, r72, r73, r74, r75,
        r76, r77, r78, r79, r80, r81, r83, r84, r85, r86, r87, r88, r90 = V(90), r92;
    r14 = FS(r42, r89);                         // @0x6918
    r26 = ldq(ls, 0x8400);
    r19 = spu_ila(0x10203);
    r24 = ldq(ls, 0x8410);
    r21 = spu_ilhu(0x3F80);
    r47 = spu_rotqbyi(r90, 8);
    r22 = spu_ilhu(0x3F00);
    r73 = ldq(ls, sp + 0xC0);
    r50 = spu_ori(r90, 0);
    r23 = ldq(ls, sp + 0xD0);
    r70 = ldq(ls, sp + 0xE0);
    r5 = FM(r14, r14);
    r20 = ldq(ls, sp + 0xF0);
    r4 = spu_cwd(r1, 0);
    r87 = spu_shufb(r90, r90, r19);
    r86 = spu_shufb(r47, r47, r19);
    r48 = spu_rotqbyi(r90, 12);
    r46 = spu_rotqbyi(r90, 4);
    r79 = spu_shufb(r5, r5, r26);
    r18 = spu_shufb(r5, r5, r24);
    r74 = spu_cwd(r1, 4);
    r75 = spu_shufb(r87, r20, r4);              // @0x6974
    r69 = FA(r5, r79);
    r78 = spu_shufb(r87, r73, r4);
    r20 = spu_il(0);
    r7 = spu_shufb(r86, r70, r4);
    r87 = FS(r39, r89);
    r77 = spu_shufb(r86, r23, r4);
    r73 = FS(r40, r89);
    r76 = spu_shufb(r46, r46, r19);
    r70 = FS(r41, r89);
    r72 = spu_shufb(r48, r48, r19);
    r67 = spu_cwd(r1, 8);
    r68 = FA(r69, r18);
    r61 = spu_cwd(r1, 12);
    r71 = spu_shufb(r76, r77, r74);             // @0x69B4
    r57 = FM(r87, r87);
    r3 = spu_shufb(r76, r78, r74);
    r51 = FM(r73, r73);
    r90 = spu_shufb(r72, r75, r74);
    r37 = FM(r70, r70);
    r66 = spu_shufb(r72, r7, r74);
    r63 = spu_shufb(r20, r71, r67);
    r43 = spu_shufb(r68, r68, r19);
    r64 = spu_shufb(r20, r3, r67);
    r65 = spu_shufb(r20, r90, r67);
    r8 = spu_shufb(r20, r66, r67);
    r15 = spu_frsqest(r43);                     // @0x69E4
    r56 = spu_shufb(r20, r64, r61);
    r60 = spu_shufb(r20, r65, r61);
    r59 = spu_shufb(r20, r63, r61);
    r34 = spu_fi(r43, r15);
    r58 = spu_shufb(r20, r8, r61);
    stq(ls, sp + 0xC0, r56);                    // @0x6A00
    stq(ls, sp + 0xF0, r60);
    stq(ls, sp + 0xD0, r59);
    stq(ls, sp + 0xE0, r58);
    r45 = ldq(ls, st);                          // @0x6A10
    r18 = spu_fsmbi(0xFFF0);
    r44 = FM(r34, r34);
    r62 = spu_shufb(r57, r57, r26);
    r35 = FM(r34, r22);
    r55 = spu_shufb(r57, r57, r24);
    r52 = spu_shufb(r51, r51, r26);
    r25 = spu_shufb(r51, r51, r24);
    r54 = FA(r57, r62);
    r2 = spu_rotqbyi(r45, 8);
    r38 = spu_shufb(r37, r37, r26);
    r33 = FNMS(r43, r44, r21);
    r10 = spu_shufb(r37, r37, r24);
    r36 = FA(r51, r52);
    r49 = ldq(ls, 0x1B980);                     // @0x6A4C
    r6 = spu_shufb(r2, r2, r19);
    r9 = FA(r37, r38);
    r53 = FA(r54, r55);
    r30 = FMA(r33, r35, r34);
    r11 = FA(r36, r25);
    r23 = spu_cgti(r49, 0);
    r31 = FA(r9, r10);
    r27 = spu_shufb(r53, r53, r19);
    r29 = FM(r14, r30);
    r84 = spu_shufb(r11, r11, r19);
    r32 = spu_frsqest(r27);
    r88 = spu_shufb(r31, r31, r19);
    r17 = spu_frsqest(r84);
    r13 = spu_and(r29, r18);                    // @0x6A84
    r85 = spu_fi(r27, r32);
    r28 = spu_frsqest(r88);
    r83 = FS(r13, r82);
    r77 = spu_fi(r84, r17);
    r76 = spu_fi(r88, r28);
    r16 = FM(r85, r85);
    r59 = FMA(r83, r6, r82);
    r81 = FM(r85, r22);
    r12 = FM(r77, r77);
    r86 = FM(r77, r22);
    r92 = FM(r76, r76);
    r80 = FNMS(r27, r16, r21);
    r71 = FM(r59, r59);
    r78 = FM(r76, r22);
    r79 = FNMS(r84, r12, r21);
    r75 = FNMS(r88, r92, r21);
    r4 = FMA(r80, r81, r85);                    // @0x6AC8
    r5 = spu_shufb(r71, r71, r26);
    r68 = spu_shufb(r71, r71, r24);
    r7 = FMA(r79, r86, r77);
    r90 = FA(r71, r5);
    r74 = FM(r87, r4);
    r3 = FMA(r75, r78, r76);
    r69 = FM(r73, r7);
    r67 = FA(r90, r68);
    r72 = spu_and(r74, r18);
    r65 = FM(r70, r3);
    r52 = FS(r72, r82);
    r66 = spu_and(r69, r18);
    r14 = FS(r66, r82);                         // @0x6B00
    r62 = spu_shufb(r67, r67, r19);
    r15 = spu_and(r65, r18);
    r79 = FS(r15, r82);
    r64 = spu_frsqest(r62);
    r8 = spu_fi(r62, r64);
    r63 = FM(r8, r8);
    r61 = FM(r8, r22);
    r60 = FNMS(r62, r63, r21);
    r56 = FMA(r60, r61, r8);
    r58 = FM(r59, r56);
    r57 = spu_and(r58, r18);
    stq(ls, sp + 0x80, r57);                    // @0x6B34
    r55 = ldq(ls, st);
    r54 = spu_rotqbyi(r55, 8);
    r53 = spu_shufb(r54, r54, r19);
    r33 = FMA(r52, r53, r82);
    r45 = FM(r33, r33);
    r51 = spu_shufb(r45, r45, r26);
    r44 = spu_shufb(r45, r45, r24);
    r43 = FA(r45, r51);
    r38 = FA(r43, r44);
    r25 = spu_shufb(r38, r38, r19);
    r2 = spu_frsqest(r25);
    r35 = spu_fi(r25, r2);
    r37 = FM(r35, r35);
    r36 = FM(r35, r22);
    r34 = FNMS(r25, r37, r21);
    r11 = FMA(r34, r36, r35);
    r32 = FM(r33, r11);
    r10 = spu_and(r32, r18);
    stq(ls, sp + 0x90, r10);                    // @0x6B80
    r9 = ldq(ls, st);
    r31 = spu_rotqbyi(r9, 8);
    r30 = spu_shufb(r31, r31, r19);
    r88 = FMA(r14, r30, r82);
    r29 = FM(r88, r88);
    r17 = spu_shufb(r29, r29, r26);
    r28 = spu_shufb(r29, r29, r24);
    r27 = FA(r29, r17);
    r13 = FA(r27, r28);
    r81 = spu_shufb(r13, r13, r19);
    r16 = spu_frsqest(r81);
    r80 = spu_fi(r81, r16);
    r83 = FM(r80, r80);
    r85 = FM(r80, r22);
    r84 = FNMS(r81, r83, r21);
    r92 = FMA(r84, r85, r80);
    r87 = FM(r88, r92);
    r86 = spu_and(r87, r18);
    stq(ls, sp + 0xA0, r86);                    // @0x6BCC
    r12 = ldq(ls, st);
    r6 = spu_rotqbyi(r12, 8);
    r77 = spu_shufb(r6, r6, r19);
    r69 = FMA(r79, r77, r82);
    r76 = FM(r69, r69);
    r78 = spu_shufb(r76, r76, r26);
    r75 = spu_shufb(r76, r76, r24);
    r74 = FA(r76, r78);
    r73 = FA(r74, r75);
    r72 = spu_shufb(r73, r73, r19);
    r4 = spu_frsqest(r72);
    r71 = spu_fi(r72, r4);
    r7 = FM(r71, r71);
    r5 = FM(r71, r22);
    r3 = FNMS(r72, r7, r21);
    r70 = FMA(r3, r5, r71);
    r68 = FM(r69, r70);
    r90 = spu_and(r68, r18);
    stq(ls, sp + 0xB0, r90);                    // @0x6C18
#define W(n) V(n) = r##n;
    W(2) W(3) W(4) W(5) W(6) W(7) W(8) W(9) W(10) W(11) W(12) W(13) W(14) W(15) W(16) W(17) W(18) W(19) W(20) W(21)
    W(22) W(23) W(24) W(25) W(26) W(27) W(28) W(29) W(30) W(31) W(32) W(33) W(34) W(35) W(36) W(37) W(38) W(43) W(44)
    W(45) W(46) W(47) W(48) W(49) W(50) W(51) W(52) W(53) W(54) W(55) W(56) W(57) W(58) W(59) W(60) W(61) W(62) W(63)
    W(64) W(65) W(66) W(67) W(68) W(69) W(70) W(71) W(72) W(73) W(74) W(75) W(76) W(77) W(78) W(79) W(80) W(81) W(83)
    W(84) W(85) W(86) W(87) W(88) W(90) W(92)
#undef W
    return 1;
}
#undef V
#undef FM
#undef FA
#undef FS
#undef FMA
#undef FNMS

const kz2_native_entry kz2_native_particles[] = {
    { 77, "KZ2_NATIVE_JOB_VJCLEAR", "Particles.VertexJob", "job_00cd7180", 0x411Cu, vj_bss_411C, "bss_clear", 0, 0, 0,
      0x407Cu },
    { 78, "KZ2_NATIVE_JOB_VJCOPY", "Particles.VertexJob", "job_00cd7180", 0x7F00u, vj_memcpy_7F00, "vj_memcpy", 0x8580u,
      0x8680u, 0x2a2ecd46ad5ff165ull, 0 },
    { 79, "KZ2_NATIVE_JOB_VJVERT", "Particles.VertexJob", "job_00cd7180", 0x50F8u, vj_vertex_50F8, "vj_vertex", 0x8400u,
      0x8430u, 0x061a2e8839fdd9d5ull, 0 },
    { 81, "KZ2_NATIVE_JOB_VJLIGHT|KZ2_NATIVE_JOB_VJVERT", "Particles.VertexJob", "job_00cd7180", 0x50F8u,
      vj_vertex_light, "vj_light", 0x8400u, 0x8430u, 0x061a2e8839fdd9d5ull, 0 },
    { 85, "KZ2_NATIVE_JOB_VJNORM", "Particles.VertexJob", "job_00cd7180", 0x6918u, vj_norm_6918, "vj_norm", 0, 0, 0,
      0x6C1Cu },
};
const unsigned kz2_native_particles_n = sizeof kz2_native_particles / sizeof kz2_native_particles[0];
