/* SPDX-License-Identifier: MIT */
#include <assert.h>
#include "audio_output.h"
#include "adec_ac3_channels.h"

static void check_format(unsigned request, unsigned endpoint_channels, unsigned endpoint_mask,
                         unsigned channels, unsigned mask)
{
    const AudioOutputFormat format = audio_output_format(request, endpoint_channels, endpoint_mask);
    assert(format.channels == channels && format.mask == mask);
}

static void near(float actual, float expected)
{
    const float error = actual - expected;
    assert(error > -0.00001f && error < 0.00001f);
}

int main(void)
{
    const int expected_ac3[] = {0, 2, 1, 4, 5, 3};
    for (int channel = 0; channel < 6; ++channel) {
        assert(adec_ac3_source_channel(6, 1, channel) == expected_ac3[channel]);
        assert(adec_ac3_source_channel(6, 0, channel) == channel);
    }
    assert(adec_ac3_source_channel(2, 0, 1) == 1);
    assert(adec_ac3_source_channel(8, 0, 7) == 7);

    check_format(0, 6, 0x03f, 6, 0x03f);
    check_format(0, 8, 0x63f, 6, 0x60f);
    check_format(0, 3, 0x00b, 3, 0x00b);
    check_format(0, 6, 0, 2, 0x003);
    check_format(2, 6, 0x03f, 2, 0x003);
    check_format(3, 6, 0x03f, 3, 0x00b);
    check_format(3, 3, 0x007, 2, 0x003);
    check_format(6, 6, 0x60f, 6, 0x60f);
    check_format(6, 2, 0x003, 2, 0x003);
    check_format(6, 3, 0x00b, 2, 0x003);

    const float guest[8] = {0.1f, 0.2f, 0.3f, 0.4f, 0.2f, 0.3f, 0.1f, 0.2f};
    float mix[6] = {0};
    audio_output_mix_frame(guest, 6, mix);
    for (unsigned ch = 0; ch < 4; ++ch)
        near(mix[ch], guest[ch]);
    near(mix[4], 0.3f);
    near(mix[5], 0.5f);

    audio_output_mix_frame(guest, 3, mix);
    near(mix[0], 0.4421f);
    near(mix[1], 0.6221f);
    near(mix[2], 0.4f);
    audio_output_mix_frame(guest, 2, mix);
    near(mix[0], 0.6421f);
    near(mix[1], 0.8221f);

    const float stereo[8] = {0.25f, -0.5f};
    audio_output_mix_frame(stereo, 6, mix);
    near(mix[0], 0.25f);
    near(mix[1], -0.5f);
    for (unsigned ch = 2; ch < 6; ++ch)
        near(mix[ch], 0.0f);
    return 0;
}
