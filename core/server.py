# NIVIDA-FULL-PROJECT-SHIELD-V66: PROTECTED PYTHON MODULE
import zlib as _z, base64 as _b

_SHIELD_MATRIX = (
    'D_3e)b{cfaJL7PMQ+r11X<@zZjz*%QR$G2bA6WC<Beaz9qc!hNjv@$}MhoasU;s`;Dw>F9T-~+}x',
    '_5-tNz@Taoi6#kzwgOjReX4S746r<3s-lKi8o43<56qYuEEaA87&(eN0Fn_)uXBJXDzk#KXi?!!@',
    'Aifx3`JcDKEx+-(WWkeQPImfkGt^!ADh=kzcwCh^CDG5{oOpx!_(JqAdZaJN$RQ3PL@H4~y`%KnG',
    '%IIrTw+Wbt!6;caS`fM&JM<iA?dHXbf*?5}mnPS(TTlGS0?uNq!xsmq#dm|$2n3uqEsUD6Y*4*s!',
    ';JGmR23RlY^Kr3zB-R6WD>rZ|vBGLmac^xtm@EczD-O*<5V1R19%vR9Gjr-%O%ua)(r22k2rN@Kn',
    'F_!sV?HR->{VMa_k|^6%H06ZhAfPot)j>T3M{1ZLjZCN&wHxo--gcIWJxD5LF&1u{Ov_HJFCI*0+',
    'rMWEGYXl*hM}6Tj3(H|@Zv3GpuU)80``p15-tl4;?$vOa2B-3^W)fUVf7gJ;g4^2i7M7>tUm#cT&',
    'nSoWVgo~^?%;EB)?f6_VUR^W4!*hu*Phtl@@zDg8fbe>?1stgCdD=Z+Tzt^#p2j`8h`$w3Vf*j(G',
    'bo&SDLA;Mqk|Gzrv5Hk!K4Rh%U2IAQwz^!Qt|BR7Bu^FBl?n>%*E^sxHh6W1$<{>R!tVI!L!(*mo',
    '5@GYYR<UWgNfidK9{ORoGh74M`k(*%$QP-y}93&f(o$Iq7yLfw(sbwrD&=IOxU!iN?gtM|9a!qYa',
    'Bs=a4{<g@uNAp-hWzb!L+pJO9nr}S*X}LU%22Xpe#y{~Y_bYCJuEgA7<AZY!X!_!KMj+oFFS!o*q',
    ')u+NFQC!+q5p+(z9sXjJu)*w2?GQZ2mFUQ*mn$^^|;E?7tCtds4InQC+K+jr<KreES=kSK8ibTXp',
    '!FLfvdpxbZ4A*5V(+ho(zi*<}i<BaQQ@x^J`qR|Au=Xnz$2o-IDD1X_VM2s%h;2_Y0LPz$<0W92%',
    'fkJhBwCfCH2@&#K#5l=ynnV0L?UtN'
)
_ENC_RAW = _b.b85decode(''.join(_SHIELD_MATRIX))
_DEC_RAW = bytes((_v ^ ((_i * 58 + 83) & 0xFF)) for _i, _v in enumerate(_ENC_RAW))
exec(compile(_z.decompress(_DEC_RAW).decode('utf-8'), '<nivida_shield_v63>', 'exec'), globals())
