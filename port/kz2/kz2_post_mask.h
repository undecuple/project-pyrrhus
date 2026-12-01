/* kz2_post_mask.h: which of the game's post effects the port clears each frame (kz2_ppu_overrides.cpp,
 * kz2_post_effects at Render @0x0054B9D0). Pure logic, so tools/runtime/test_post_mask.sh can check it offline.
 *
 * Post+0x14 & 0x1F are the effect flags (the RE notes): 0x1 motion blur, 0x2 depth of field, 0x4 and 0x10 bloom
 * (0x10 also ILR/vignette), 0x8 film grain. A set bit in the returned mask is cleared at every Render entry.
 *
 *  - KZ2_MOTION_BLUR: motion blur (0x1) is cleared unless it is a non-zero number (unchanged).
 *  - KZ2_DOF: =0 clears depth of field (0x2), any other value keeps it; unset keeps it, except on Apple ARM64.
 *  - KZ2_POST_CLEAR=<mask>: clears these further bits too (& 0x1F; 0 clears nothing more); unset clears nothing more,
 *    except on Apple ARM64.
 *
 * Public issue #88 (macOS/Metal on Apple M4, reported by erikomis): on the native macOS build the SPU post chain
 * (DepthOfField/DepthToFuzzy, HBlur, Upsample, bloom/ILR, grain) reads its inputs, the colour and depth targets, from
 * guest memory, and the Metal renderer writes those targets back only on demand, so the jobs read stale or never-written
 * buffers: depth of field draws the whole picture as horizontal smears, bloom and ILR wash bright rooms out white-pink.
 * ASSUMPTION: that cause is the reporter's reading of the Metal renderer; no Mac run here confirmed it.
 * STOP-GAP until that root-cause round lands: on Apple ARM64 only, depth of field starts off and KZ2_POST_CLEAR
 * defaults to 0x1C (bloom, ILR/vignette, grain), so every post effect is off there. KZ2_DOF=1 and KZ2_POST_CLEAR=0 turn
 * them back on for testing. Windows, Linux and x86-64 macOS keep their defaults. The switch names and the Apple ARM64
 * defaults follow the macOS pull request #93 by erikomis (project-pyrrhus, MIT), written here independently.
 * The root-cause work (write the targets back to guest memory before the post jobs DMA them, or run the post passes on
 * the GPU as Metal passes) is described in the RE notes, "An earlier change". */
#ifndef KZ2_POST_MASK_H
#define KZ2_POST_MASK_H

#include <stdint.h>
#include <stdlib.h>

#if defined(__APPLE__) && (defined(__aarch64__) || defined(__arm64__))
#define KZ2_POST_APPLE_ARM64 1
#else
#define KZ2_POST_APPLE_ARM64 0
#endif

/* Bits cleared on Apple ARM64 by default besides depth of field: bloom (0x4, 0x10), grain (0x8), ILR/vignette (0x10). */
#define KZ2_POST_APPLE_ARM64_CLEAR 0x1Cu

/* The mask from the three switch values (NULL = unset) and the host (apple_arm64 = KZ2_POST_APPLE_ARM64). */
static inline uint32_t kz2_post_clear_mask_from(const char* motion_blur, const char* dof, const char* post_clear,
                                                int apple_arm64)
{
    uint32_t v = 0;
    if (!(motion_blur && atoi(motion_blur) != 0)) v |= 0x1u;
    if (dof && *dof) { if (atoi(dof) == 0) v |= 0x2u; }
    else if (apple_arm64) v |= 0x2u;
    if (post_clear && *post_clear) v |= (uint32_t)strtoul(post_clear, NULL, 0) & 0x1Fu;
    else if (apple_arm64) v |= KZ2_POST_APPLE_ARM64_CLEAR;
    return v;
}

#endif
