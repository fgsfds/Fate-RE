"""Verified low-word assignments in the software floating-point runtime."""

PLACEMENTS = (
    ('fp_set_low_ax_2502_', 'fpwords', (0x89ab6,), '9cec23c442c0f5a1495c2bb49d96fb367104d11e67369a759aac84c285565370'),
    ('fp_set_low_ax_2504_', 'fpwords', (0x89ad2, 0x89b9d,), '81ee36a7367eb9579836e8e7669d55846152f96d4620338937e35d12dd917c13'),
    ('fp_set_low_ax_2507_', 'fpwords', (0x89a27,), 'cd82203f64473bfa6f177fc8d4041e7b0334c0b7b5e45d4cfa87fb5dcb633b97'),
    ('fp_set_low_ax_2535_', 'fpwords', (0x89b09, 0x89bde,), 'e66016b8a3493fbd1239f6a114f1a231e99b95a29c8cd533cdf9d6c103af42cf'),
    ('fp_set_low_ax_3ffe_', 'fpwords', (0x8f6d7,), 'e3e70b25ba98769bfa404c4d14990ad2cfde57dd068708782b3211449ddd151c'),
    ('extended_special_exponent_', 'expbits', (0x8f0c1,), '47fab63e088f5d84c7ca517f966b23faecf46ac616f82f806dfa81f27496f88c'),
    ('fp_set_low_di_3ffe_', 'fpwords', (0x8fcf5,), 'f8f8820f76edb7fda47851e903e5ba6c3da2f769eb3f751dbff049d6fb1c880e'),
    ('fp_set_low_di_7fff_', 'fpwords', (0x8eeb6,), 'd478f053f56a1a575c2354d65ff9d372ff3a6faf70ecc30e02fd0c905abd2cfc'),
    ('fp_set_low_dx_7fff_', 'fpwords', (0x8eb15, 0x8eb46,), 'c8a36bb12cd18b1c551213798424a06191e5eeddfac5053261cda33afa5ffa3d'),
    ('fp_set_low_si_1_', 'fpwords', (0x8d568,), 'bd7e726aa4565dc422f1772ac7cf5b06aa237afb7cd25c865e8e1c3975739421'),
    ('fp_set_low_si_3fff_', 'fpwords', (0x8fa12, 0x8f6ff,), '4c2a971e1fd0774588cffa26a8c3c4f34ed7e0cfaf59339ca7e27bb5321fca5c'),
    ('fp_set_low_si_bfff_', 'fpwords', (0x8f783,), '5d9e1543045ad37e29b60fb76b6760d32fe3921aa8e070c106b220daebeca6e7'),
    ('fp_set_low_si_ffff_', 'fpwords', (0x8ee2c,), '9fbac73eb8ce91090569b055ba132fb0bfb1f58312eb50a3e745b7c912557546'),
)
