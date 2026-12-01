/* KZ2 host test for KZ2 patch 7024 (issue #118): the identical-transfer watchdog in mfc_submit (spu_dma.h) with
 * KZ2_DMA_REPEAT_PROGRESS. Driven through the real engine with a synthetic GET and a test-owned millisecond clock,
 * like the toolkit's own runtime/spu/tests/test_spu_dma_repeat.c (whose stubs this copies).
 *   ./t off   switch unset: a job whose registers change between identical GETs is backed off 1 ms per repeat
 *             past the 2 ms window (the behaviour #118 reports), and halted after 30 s as before.
 *   ./t on    KZ2_DMA_REPEAT_PROGRESS=1: the same job is not backed off while the episode is younger than
 *             KZ2_DMA_REPEAT_PROGRESS_MS (100); a poll (registers unchanged) still sleeps 1 ms per repeat; a moving
 *             job past the 100 ms bound sleeps again; the halt after 30 s is unchanged.
 * Every GET's bytes land in the local store in both modes (the switch changes host sleeps only).
 * Built and run by tools/spu/test_dma_repeat_progress.sh against work/ps3recomp-patched (SKIP without it). */
#include <assert.h>
#include <stdint.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <time.h>
static uint8_t guest[1u << 20];
uint8_t* vm_base = guest;
uint32_t ppu_vm_size;
#include "spu_channels.c"

static unsigned long long s_fake_ms = 1000;   /* the watchdog's clock */
unsigned long long ps3_ms_now(void) { return s_fake_ms; }

static spu_context spu;
static int g_fail;
#define CHECK(c, ...) do { if (!(c)) { g_fail++; printf("FAIL %d: ", __LINE__); printf(__VA_ARGS__); putchar('\n'); } } while (0)

static double host_ms(void)
{
    struct timespec ts; clock_gettime(CLOCK_MONOTONIC, &ts);
    return (double)ts.tv_sec * 1e3 + (double)ts.tv_nsec / 1e6;
}
static unsigned g_iter;
static void get(int moving)
{
    if (moving) spu.gpr[80]._u32[0] = ++g_iter;   /* the job's loop state: a new item each pass */
    spu.mfc_eah = 0; spu.mfc_eal = 0x20000; spu.mfc_lsa = 0x5C00;
    spu.mfc_size = 512; spu.mfc_tag = 0;
    assert(mfc_submit(mfc_for(&spu), &spu, 0x40) == 0);   /* MFC_GET */
}
static double repeats_ms(unsigned n, int moving)
{
    const double t0 = host_ms();
    for (unsigned i = 0; i < n; i++) get(moving);
    return host_ms() - t0;
}

int main(int argc, char** argv)
{
    const int on = argc > 1 && !strcmp(argv[1], "on");
    spu_context_init(&spu, 0);
    spu.image_id = 46;
    for (int i = 0; i < 512; i++) guest[0x20000 + i] = (uint8_t)(i * 7 + 1);

    /* The episode starts at the 256th repeat (SPU_DMA_REPEAT_LIMIT default); inside the first 2 ms it yields. */
    const double warm = repeats_ms(300, 1);
    CHECK(warm < 250.0, "300 repeats inside the yield window took %.1f ms", warm);
    s_fake_ms += 5;   /* past SPU_DMA_REPEAT_BACKOFF_MS (2) */
    if (!on) {
        const double t = repeats_ms(20, 1);
        printf("off: 20 moving repeats past the window: %.1f ms\n", t);
        CHECK(t >= 15.0, "switch off: a moving job must still sleep 1 ms per repeat (%.1f ms)", t);
    } else {
        const double t = repeats_ms(1000, 1);
        printf("on: 1000 moving repeats past the window: %.1f ms\n", t);
        CHECK(t < 250.0, "switch on: a moving job must not be backed off (%.1f ms for 1000)", t);
        const double p = repeats_ms(20, 0);
        printf("on: 20 still repeats (a poll): %.1f ms\n", p);
        CHECK(p >= 15.0, "switch on: a poll must still sleep 1 ms per repeat (%.1f ms)", p);
        s_fake_ms += 100;   /* the episode is now older than KZ2_DMA_REPEAT_PROGRESS_MS */
        const double l = repeats_ms(20, 1);
        printf("on: 20 moving repeats past the 100 ms bound: %.1f ms\n", l);
        CHECK(l >= 15.0, "switch on: past the bound a moving job sleeps again (%.1f ms)", l);
    }
    CHECK(!memcmp(spu.ls + 0x5C00, guest + 0x20000, 512), "the GET's bytes must land in the local store");
    /* After SPU_DMA_REPEAT_SECS (30) it halts and re-arms, in both modes (reported on stderr). */
    s_fake_ms += 30u * 1000u;
    get(1);
    const double after = repeats_ms(255, 1);
    CHECK(after < 250.0, "after the halt the next 255 repeats are plain transfers (%.1f ms)", after);
    spu_mfc_release(&spu);
    if (g_fail) { printf("%d check(s) failed\n", g_fail); return 1; }
    printf("PASS: %s\n", on ? "KZ2_DMA_REPEAT_PROGRESS=1 skips the back-off for a moving job only, within its bound"
                            : "switch off: the watchdog backs off a moving job as before");
    return 0;
}

void ppu_resv_break_store(uint64_t ea)                 { (void)ea; }
void ps3_ww_report_inline(uint32_t a, uint64_t v, int w) { (void)a; (void)v; (void)w; }
uint32_t g_ww_lo = 0xFFFFFFFFu, g_ww_hi = 0;
int      g_resv_store_active = 0;
uint32_t g_barrier_sync_watch = 0;
void (*g_spurs_kernel_hook)(uint32_t) = 0;
uint32_t g_ydkj_spurs_ctx_ea = 0, g_ydkj_real_spurs_ea = 0, g_ydkj_real_taskset_ea = 0, g_ydkj_real_taskid = 0;
void spurs_ef_set_from_spu(uint32_t ea, uint16_t bits) { (void)ea; (void)bits; }
void ydkj_wake_all_event_flags(void)                   { }
uint64_t spurs_pm_build_context(uint8_t* ls, uint32_t ts, uint32_t t, uint32_t a, uint32_t b)
{ (void)ls; (void)ts; (void)t; (void)a; (void)b; return 0; }
uint32_t g_spu_image_src_ea, g_spu_image_ls_start, g_spu_image_span;
void spu_thread_publish_ctx(uint32_t tid, void* ctx) { (void)tid; (void)ctx; }
__attribute__((weak)) int g_kz2_joblog = 0;
__attribute__((weak)) void kz2_joblog_entry(spu_context* c) { (void)c; }
__attribute__((weak)) void kz2_joblog_get(spu_context* c, uint32_t a, uint32_t b, uint32_t d) { (void)c; (void)a; (void)b; (void)d; }
__attribute__((weak)) void kz2_joblog_put(spu_context* c, uint32_t a, uint32_t b) { (void)c; (void)a; (void)b; }
