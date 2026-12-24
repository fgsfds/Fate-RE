#include "bsprite.h"
#include "sndslot.h"

extern long audio_tick, audio_last_tick, audio_listener_x[], audio_listener_y[];
extern long labs(long);
extern long audio_set_volume(long, long, long), audio_set_pan(long, long, long);

void loop_finish(void)
{
    long i, distance, volume;
    if (!audio_enabled || audio_tick-audio_last_tick < 10) return;
    i = 0;
    do {
        if (sound_slots[i]->handle == -1 || !sound_slots[i]->flags || sound_slots[i]->flags == 16)
            continue;
        if (sound_slots[i]->flags & 1) {
            playback_descriptors[i].volume = audio_volume(
                sprite[sound_slots[i]->sprite].x, sprite[sound_slots[i]->sprite].y);
            playback_descriptors[i].pan = audio_pan(
                sprite[sound_slots[i]->sprite].x, sprite[sound_slots[i]->sprite].y);
        } else if (sound_slots[i]->flags & 8) {
            distance = labs(audio_listener_x[0]-sound_slots[i]->x) + labs(audio_listener_y[0]-sound_slots[i]->y);
            if (distance < 4000) {
                volume = 32000-distance*8;
                playback_descriptors[i].volume = volume | (volume << 16);
            } else playback_descriptors[i].volume = 0;
            playback_descriptors[i].pan = audio_sprite_pan(
                sprite[sound_slots[i]->sprite].x, sprite[sound_slots[i]->sprite].y);
        } else {
            playback_descriptors[i].volume = audio_volume(sound_slots[i]->x, sound_slots[i]->y);
            playback_descriptors[i].pan = audio_pan(sound_slots[i]->x, sound_slots[i]->y);
        }
        audio_set_volume(audio_driver, sound_slots[i]->handle, playback_descriptors[i].volume);
        audio_set_pan(audio_driver, sound_slots[i]->handle, playback_descriptors[i].pan);
    } while (++i < 16);
    audio_last_tick = audio_tick;
}
