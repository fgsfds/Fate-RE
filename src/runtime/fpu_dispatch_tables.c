/* x87 dispatch targets. Near pointers are bound to the recovered CODE layout. */
#pragma data_seg("_TEXT", "CODE")
typedef void (*X87Handler)(void);

extern void x87_target_address_eax(void);
extern void x87_target_address_ecx(void);
extern void x87_target_address_edx(void);
extern void x87_target_address_ebx(void);
extern void x87_target_address_esp(void);
extern void x87_target_fpu_address_absolute_context(void);
extern void x87_target_address_esi(void);
extern void x87_target_address_edi(void);
extern void x87_target_address_eax_disp8(void);
extern void x87_target_address_ecx_disp8(void);
extern void x87_target_address_edx_disp8(void);
extern void x87_target_address_ebx_disp8(void);
extern void x87_target_address_esp_disp8(void);
extern void x87_target_address_ebp_disp8(void);
extern void x87_target_address_esi_disp8(void);
extern void x87_target_address_edi_disp8(void);
extern void x87_target_address_eax_disp32(void);
extern void x87_target_address_ecx_disp32(void);
extern void x87_target_address_edx_disp32(void);
extern void x87_target_address_ebx_disp32(void);
extern void x87_target_address_esp_disp32(void);
extern void x87_target_address_ebp_disp32(void);
extern void x87_target_address_esi_disp32(void);
extern void x87_target_address_edi_disp32(void);
extern void x87_target_address_sib(void);
extern void x87_target_skip_memory_operation(void);
extern void x87_target_fadd_m32real(void);
extern void x87_target_fmul_m32real(void);
extern void x87_target_fcom_m32real(void);
extern void x87_target_fcomp_m32real(void);
extern void x87_target_fsub_m32real(void);
extern void x87_target_fsubr_m32real(void);
extern void x87_target_fdiv_m32real(void);
extern void x87_target_fdivr_m32real(void);
extern void x87_target_fld_m32real(void);
extern void x87_target_fst_m32real(void);
extern void x87_target_fstp_m32real(void);
extern void x87_target_fldenv(void);
extern void x87_target_fldcw(void);
extern void x87_target_fnstenv(void);
extern void x87_target_fnstcw(void);
extern void x87_target_fiadd_m32int(void);
extern void x87_target_fimul_m32int(void);
extern void x87_target_ficom_m32int(void);
extern void x87_target_ficomp_m32int(void);
extern void x87_target_fisub_m32int(void);
extern void x87_target_fisubr_m32int(void);
extern void x87_target_fidiv_m32int(void);
extern void x87_target_fidivr_m32int(void);
extern void x87_target_fild_m32int(void);
extern void x87_target_fist_m32int(void);
extern void x87_target_fistp_m32int(void);
extern void x87_target_fadd_m64real(void);
extern void x87_target_fmul_m64real(void);
extern void x87_target_fcom_m64real(void);
extern void x87_target_fcomp_m64real(void);
extern void x87_target_fsub_m64real(void);
extern void x87_target_fsubr_m64real(void);
extern void x87_target_fdiv_m64real(void);
extern void x87_target_fdivr_m64real(void);
extern void x87_target_fld_m80real(void);
extern void x87_target_fld_m64real(void);
extern void x87_target_fst_m64real(void);
extern void x87_target_fstp_m80real(void);
extern void x87_target_fstp_m64real(void);
extern void x87_target_frstor(void);
extern void x87_target_fnsave(void);
extern void x87_target_fnstsw_m16(void);
extern void x87_target_fiadd_m16int(void);
extern void x87_target_fimul_m16int(void);
extern void x87_target_ficom_m16int(void);
extern void x87_target_ficomp_m16int(void);
extern void x87_target_fisub_m16int(void);
extern void x87_target_fisubr_m16int(void);
extern void x87_target_fidiv_m16int(void);
extern void x87_target_fidivr_m16int(void);
extern void x87_target_fild_m16int(void);
extern void x87_target_fist_m16int(void);
extern void x87_target_fistp_m16int(void);
extern void x87_target_skip_bcd_load(void);
extern void x87_target_load_integer_low_dword(void);
extern void x87_target_pop_without_bcd_store(void);
extern void x87_target_store_integer_low_dword(void);
extern void x87_target_skip_register_operation(void);
extern void x87_target_dispatch_fnop(void);
extern void x87_target_fadd_st0_sti(void);
extern void x87_target_fmul_st0_sti(void);
extern void x87_target_fcom_sti(void);
extern void x87_target_fcomp_sti(void);
extern void x87_target_fsub_st0_sti(void);
extern void x87_target_fsubr_st0_sti(void);
extern void x87_target_fdiv_st0_sti(void);
extern void x87_target_fdivr_st0_sti(void);
extern void x87_target_fld_sti(void);
extern void x87_target_fxch_sti(void);
extern void x87_target_dispatch_sign_test(void);
extern void x87_target_dispatch_constant(void);
extern void x87_target_dispatch_d9_stack(void);
extern void x87_target_dispatch_d9_math(void);
extern void x87_target_dispatch_fucompp(void);
extern void x87_target_dispatch_fpu_control(void);
extern void x87_target_fadd_sti_st0(void);
extern void x87_target_fmul_sti_st0(void);
extern void x87_target_fsubr_sti_st0(void);
extern void x87_target_fsub_sti_st0(void);
extern void x87_target_fdivr_sti_st0(void);
extern void x87_target_fdiv_sti_st0(void);
extern void x87_target_ffree_sti(void);
extern void x87_target_fst_sti(void);
extern void x87_target_fucom_sti(void);
extern void x87_target_fucomp_sti(void);
extern void x87_target_fstp_sti(void);
extern void x87_target_faddp(void);
extern void x87_target_fmulp(void);
extern void x87_target_dispatch_fcompp(void);
extern void x87_target_fsubrp(void);
extern void x87_target_fsubp(void);
extern void x87_target_fdivrp(void);
extern void x87_target_fdivp(void);
extern void x87_target_dispatch_fnstsw(void);

const X87Handler x87_address_dispatch[48] = {
    x87_target_address_eax, x87_target_address_ecx, x87_target_address_edx, x87_target_address_ebx, x87_target_address_sib, x87_target_fpu_address_absolute_context, x87_target_address_esi, x87_target_address_edi,
    x87_target_address_eax_disp8, x87_target_address_ecx_disp8, x87_target_address_edx_disp8, x87_target_address_ebx_disp8, x87_target_address_sib, x87_target_address_ebp_disp8, x87_target_address_esi_disp8, x87_target_address_edi_disp8,
    x87_target_address_eax_disp32, x87_target_address_ecx_disp32, x87_target_address_edx_disp32, x87_target_address_ebx_disp32, x87_target_address_sib, x87_target_address_ebp_disp32, x87_target_address_esi_disp32, x87_target_address_edi_disp32,
    x87_target_address_eax, x87_target_address_ecx, x87_target_address_edx, x87_target_address_ebx, x87_target_address_esp, x87_target_fpu_address_absolute_context, x87_target_address_esi, x87_target_address_edi,
    x87_target_address_eax_disp8, x87_target_address_ecx_disp8, x87_target_address_edx_disp8, x87_target_address_ebx_disp8, x87_target_address_esp_disp8, x87_target_address_ebp_disp8, x87_target_address_esi_disp8, x87_target_address_edi_disp8,
    x87_target_address_eax_disp32, x87_target_address_ecx_disp32, x87_target_address_edx_disp32, x87_target_address_ebx_disp32, x87_target_address_esp_disp32, x87_target_address_ebp_disp32, x87_target_address_esi_disp32, x87_target_address_edi_disp32
};

const X87Handler x87_memory_dispatch[64] = {
    x87_target_fadd_m32real, x87_target_fld_m32real, x87_target_fiadd_m32int, x87_target_fild_m32int, x87_target_fadd_m64real, x87_target_fld_m64real, x87_target_fiadd_m16int, x87_target_fild_m16int,
    x87_target_fmul_m32real, x87_target_skip_memory_operation, x87_target_fimul_m32int, x87_target_skip_memory_operation, x87_target_fmul_m64real, x87_target_skip_memory_operation, x87_target_fimul_m16int, x87_target_skip_memory_operation,
    x87_target_fcom_m32real, x87_target_fst_m32real, x87_target_ficom_m32int, x87_target_fist_m32int, x87_target_fcom_m64real, x87_target_fst_m64real, x87_target_ficom_m16int, x87_target_fist_m16int,
    x87_target_fcomp_m32real, x87_target_fstp_m32real, x87_target_ficomp_m32int, x87_target_fistp_m32int, x87_target_fcomp_m64real, x87_target_fstp_m64real, x87_target_ficomp_m16int, x87_target_fistp_m16int,
    x87_target_fsub_m32real, x87_target_fldenv, x87_target_fisub_m32int, x87_target_skip_memory_operation, x87_target_fsub_m64real, x87_target_frstor, x87_target_fisub_m16int, x87_target_skip_bcd_load,
    x87_target_fsubr_m32real, x87_target_fldcw, x87_target_fisubr_m32int, x87_target_fld_m80real, x87_target_fsubr_m64real, x87_target_skip_memory_operation, x87_target_fisubr_m16int, x87_target_load_integer_low_dword,
    x87_target_fdiv_m32real, x87_target_fnstenv, x87_target_fidiv_m32int, x87_target_skip_memory_operation, x87_target_fdiv_m64real, x87_target_fnsave, x87_target_fidiv_m16int, x87_target_pop_without_bcd_store,
    x87_target_fdivr_m32real, x87_target_fnstcw, x87_target_fidivr_m32int, x87_target_fstp_m80real, x87_target_fdivr_m64real, x87_target_fnstsw_m16, x87_target_fidivr_m16int, x87_target_store_integer_low_dword
};

const X87Handler x87_register_dispatch[64] = {
    x87_target_fadd_st0_sti, x87_target_fld_sti, x87_target_skip_register_operation, x87_target_skip_register_operation, x87_target_fadd_sti_st0, x87_target_ffree_sti, x87_target_faddp, x87_target_ffree_sti,
    x87_target_fmul_st0_sti, x87_target_fxch_sti, x87_target_skip_register_operation, x87_target_skip_register_operation, x87_target_fmul_sti_st0, x87_target_fxch_sti, x87_target_fmulp, x87_target_fxch_sti,
    x87_target_fcom_sti, x87_target_dispatch_fnop, x87_target_skip_register_operation, x87_target_skip_register_operation, x87_target_fcom_sti, x87_target_fst_sti, x87_target_skip_register_operation, x87_target_fst_sti,
    x87_target_fcomp_sti, x87_target_fstp_sti, x87_target_skip_register_operation, x87_target_skip_register_operation, x87_target_fcomp_sti, x87_target_fstp_sti, x87_target_dispatch_fcompp, x87_target_fstp_sti,
    x87_target_fsub_st0_sti, x87_target_dispatch_sign_test, x87_target_skip_register_operation, x87_target_dispatch_fpu_control, x87_target_fsubr_sti_st0, x87_target_fucom_sti, x87_target_fsubrp, x87_target_dispatch_fnstsw,
    x87_target_fsubr_st0_sti, x87_target_dispatch_constant, x87_target_dispatch_fucompp, x87_target_skip_register_operation, x87_target_fsub_sti_st0, x87_target_fucomp_sti, x87_target_fsubp, x87_target_skip_register_operation,
    x87_target_fdiv_st0_sti, x87_target_dispatch_d9_stack, x87_target_skip_register_operation, x87_target_skip_register_operation, x87_target_fdivr_sti_st0, x87_target_skip_register_operation, x87_target_fdivrp, x87_target_skip_register_operation,
    x87_target_fdivr_st0_sti, x87_target_dispatch_d9_math, x87_target_skip_register_operation, x87_target_skip_register_operation, x87_target_fdiv_sti_st0, x87_target_skip_register_operation, x87_target_fdivp, x87_target_skip_register_operation
};

/* Secondary D9 dispatch uses the low three bits of the mod/rm byte. */
extern void x87_target_fchs(void);
extern void x87_target_fabs(void);
extern void x87_target_ftst(void);
extern void x87_target_fxam(void);
extern void x87_target_fld1(void);
extern void x87_target_fldl2t(void);
extern void x87_target_fldl2e(void);
extern void x87_target_fldpi(void);
extern void x87_target_fldlg2(void);
extern void x87_target_fldln2(void);
extern void x87_target_fldz(void);
extern void x87_target_f2xm1(void);
extern void x87_target_fyl2x(void);
extern void x87_target_fptan(void);
extern void x87_target_fpatan(void);
extern void x87_target_fxtract(void);
extern void x87_target_fprem1(void);
extern void x87_target_fdecstp(void);
extern void x87_target_fincstp(void);
extern void x87_target_fprem(void);
extern void x87_target_fyl2xp1(void);
extern void x87_target_fsqrt(void);
extern void x87_target_fsincos(void);
extern void x87_target_frndint(void);
extern void x87_target_fscale(void);
extern void x87_target_fsin(void);
extern void x87_target_fcos(void);

const X87Handler x87_sign_test_dispatch[8] = {
    x87_target_fchs, x87_target_fabs,
    x87_target_skip_register_operation, x87_target_skip_register_operation,
    x87_target_ftst, x87_target_fxam,
    x87_target_skip_register_operation, x87_target_skip_register_operation
};

const X87Handler x87_constant_dispatch[8] = {
    x87_target_fld1, x87_target_fldl2t,
    x87_target_fldl2e, x87_target_fldpi,
    x87_target_fldlg2, x87_target_fldln2,
    x87_target_fldz, x87_target_skip_register_operation
};

const X87Handler x87_d9_stack_dispatch[8] = {
    x87_target_f2xm1, x87_target_fyl2x,
    x87_target_fptan, x87_target_fpatan,
    x87_target_fxtract, x87_target_fprem1,
    x87_target_fdecstp, x87_target_fincstp
};

const X87Handler x87_d9_math_dispatch[8] = {
    x87_target_fprem, x87_target_fyl2xp1,
    x87_target_fsqrt, x87_target_fsincos,
    x87_target_frndint, x87_target_fscale,
    x87_target_fsin, x87_target_fcos
};

/* The low three opcode bits index the secondary register tables.
 * Reserved encodings take the same skip path as the primary table. */
extern void x87_target_fnop(void);
extern void x87_target_fucompp(void);
extern void x87_target_fnclex(void);
extern void x87_target_reset_emulator(void);
extern void x87_target_fcompp(void);
extern void x87_target_fnstsw_ax(void);

#define SKIP x87_target_skip_register_operation

const X87Handler x87_fnop_dispatch[8] = {
    x87_target_fnop, SKIP, SKIP, SKIP, SKIP, SKIP, SKIP, SKIP
};

const X87Handler x87_fucompp_dispatch[8] = {
    SKIP, x87_target_fucompp, SKIP, SKIP, SKIP, SKIP, SKIP, SKIP
};

const X87Handler x87_fpu_control_dispatch[8] = {
    SKIP, SKIP, x87_target_fnclex, x87_target_reset_emulator,
    SKIP, SKIP, SKIP, SKIP
};

const X87Handler x87_fcompp_dispatch[8] = {
    SKIP, x87_target_fcompp, SKIP, SKIP, SKIP, SKIP, SKIP, SKIP
};

const X87Handler x87_fnstsw_dispatch[8] = {
    x87_target_fnstsw_ax, SKIP, SKIP, SKIP, SKIP, SKIP, SKIP, SKIP
};

#undef SKIP
#pragma data_seg()
