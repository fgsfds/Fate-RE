extern const volatile short tile_height[4096]; extern volatile short interaction_state_729dc[16];
extern volatile short sprite_tile_base, sprite_hitag_base; extern volatile long sprite_z_base, player_z_base;
extern long in_eax(long);
#pragma aux in_eax = "" parm [eax] value [eax] modify exact [];
extern long in_edx(long);
#pragma aux in_edx = "" parm [edx] value [edx] modify exact [];
void interact_vertical_prefix_context(unsigned long sprite_offset,unsigned long player_offset);
#pragma aux interact_vertical_prefix_context parm [ebx] [ecx] modify exact [eax edx];
typedef union { long full; unsigned short low; unsigned char byte[4]; } RegisterWord;
void interact_vertical_prefix_context(unsigned long sprite_offset,unsigned long player_offset)
{
 long tile,z,height,delta; RegisterWord tag;
 tile=in_eax(*(volatile short *)((volatile unsigned char *)&sprite_tile_base+sprite_offset));
 z=in_edx(*(volatile long *)((volatile unsigned char *)&sprite_z_base+sprite_offset));
 height=in_eax(tile_height[tile]);
 z=in_edx(z>>8); height=in_eax(height>>1); z=in_edx(z-height);
 delta=in_eax(z);
 z=in_edx((*(volatile long *)((volatile unsigned char *)&player_z_base+player_offset))>>8);
 z=in_edx(z-delta); delta=in_eax(z);
 delta=in_eax(delta<0?-delta:delta);
 if(delta>55)return;
 tag.full=in_eax(delta);
 tag.low=*(volatile short *)((volatile unsigned char *)&sprite_hitag_base+sprite_offset);
 tag.byte[1]=0; tag.full=in_eax(tag.full);
 if(tag.full<1||tag.full>15)return;
 interaction_state_729dc[tag.full]=1;
}
