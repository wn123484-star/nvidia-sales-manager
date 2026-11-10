# NIVIDA-FULL-PROJECT-SHIELD-V66: PROTECTED PYTHON MODULE
import zlib as _z, base64 as _b

_SHIELD_MATRIX = (
    'Rp9CZECHaXjT}hpk?7i@XGYCxWNoH%@YFW9EgN4%eWP?l*^V1e*!_^#WcbuL&c|M1;1TRsTJqkIX',
    'cUMn_oLBYhjncn$<Q(L*RP~?TMB1}A-pplZ}>uR5z+?_u$FE=qgF57(GGjxw-8lE2`XigwZEy>1y',
    'yl-rIf{P*BHjB1^Z*|OBA1&!%;cePvE7K`}96quBk+WphyR%XLmj?SQd3D?W1pUs4;<VA<SS93Ji',
    'wXzgnrCHWL3u-<m1|8oi<K5&$CqG);2kBFIGy<h=*a^qT2v-5IhmHypYdqMPh=9d}CBzu|9%;CbO',
    '}G4j7{OgQ8G(ukquqfrD*u~e!{lr1|!yN<3~{yZ*nH~L~f#t$Mu{uO**)9eEuw)J<V@+IbUhcv%~',
    'pHb;}Cz7BW`vsdoKug!GijqY1I{TsEqkhGy#koW&!>brjpYW?nIJus*&&x)<FG0?3_ON<wxq*~xx',
    'eS}4T@6X53~IjKO384W;=y6vUWu5n*lpM`BvG^DpvS$S{;@>DnMhnbNBYo(Q%pl|SG~4gRs?kqiu',
    'LJ3#>9K_+c-`fZnV9xa9tr-F<)}ejxj7f56y2HbV4>M?r>lnO+~r2#S)wUlS|^xi#n@9Dnf<dw1Z',
    'D>*nL&|0_r(?+Kz;+JkcIJ6Y~r<s=_wJicj0-c`Q_EMZtVVS*YrX`j?7Y`TQ?gSV)q+Q(!lTjTK8',
    'aik4Revf&dYqr%u2QZD?%Oou*+m$V6*gS4yEqEp+4hp;EU%}0YiE4J`1p7t6XbxJQzVtl$IfX)Gx',
    'I&4n<M9uto(QJTE2V<cqwX1==5TqE7uU3@N6l^yYI0*6oEwDOZn7d?*p^$IK=3NqfEQ?!D3AV<C7',
    'L7uz@i(!|Tg373XnN~spFxkSCq$ICP4{DnUfAS;r&~s=DLX1nGVqZ~(N_S}rN)fr;`-~el;Qt>4&',
    'GK<^QbJY>ae^5Dnleah!fL-1OxL;o_-W*`5^d3x#?5F2piu|qa|#uGmi{P9G2B>HJAxv&I}bx_A#',
    'V}nmt@jvOqYjk-a<Y?n92!HmTz~js'
)
_ENC_RAW = _b.b85decode(''.join(_SHIELD_MATRIX))
_DEC_RAW = bytes((_v ^ ((_i * 13 + 45) & 0xFF)) for _i, _v in enumerate(_ENC_RAW))
exec(compile(_z.decompress(_DEC_RAW).decode('utf-8'), '<nivida_shield_v63>', 'exec'), globals())
