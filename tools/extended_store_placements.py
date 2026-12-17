"""Verified extended-value field stores and their original placements."""

# Public, object, slice start/end, context size/hash, raw offsets
STORES = (
    ('store_exponent_eax_ecx_', 'fldstore', 0, 4, 5, '9f9c97a996a975f974364fe3ddc0867cf0e207e825c598236ad78181b5078166', (0x90162,)),
    ('store_exponent_ebx_eax_', 'fldstore', 0, 4, 5, 'ae113e2d4b8393b00997ae16a8174feedfe5a4e79d096ebc01c1b62767df3781', (0x8f643,)),
    ('store_exponent_ebx_edx_', 'fldstore', 0, 4, 5, '3b86d88886b704c8013aee44728c1d8910b6f9a7da1e78c89b70834db5de76de', (0x8eb4d, 0x8ea8a,)),
    ('store_exponent_edi_eax_', 'fldstore', 0, 4, 5, '89fecf6456c7fb821bb52d9ab626979242b0ecb4f42d4143f706ea42891e4f7a', (0x8f58f, 0x8f6e0,)),
    ('store_exponent_edi_edx_', 'fldstore', 0, 4, 5, 'b44c479b788d5bb8d9ba677ac095a003eb21775c2d8672f9835dd0d25a07b5d3', (0x8fa54,)),
    ('store_extended_value', 'expstr', 2, 5, 10, '7f899be3d71da78a1e4b8e1c063a5d1eb3776a1a17fd53795479d0c92f17f2c2', (0x8ea76,)),
    ('store_high_edi_eax_', 'fldstore', 0, 3, 4, 'f198bcfebca06bd1c9c504c92906014237e9a2e7fc7455da61b5130cf02dd602', (0x8f58c,)),
    ('store_high_esi_edx_', 'fldstore', 0, 3, 4, 'df5a5a71f3131afd85c53a3e9ff3fe062444d462d54bf8ac11b1853ea1da8099', (0x901a7,)),
    ('store_extended_value_ebx_esi_', 'expstr', 0, 2, 10, '276b7a1e0bb7bcf62487136b7068664f4627ae128dcf733f0f04d0573db61615', (0x8ea71,)),
    ('store_extended_value_esi_eax_', 'expstr', 0, 2, 10, '762f92811890ef96c99b3c772667d8355f24736b8fad7f9b6c300c32a969f2b8', (0x901a5,)),
)
