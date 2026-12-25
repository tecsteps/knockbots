"""How each robot stands. The fighting stance is the first and last frame of every clip,
so changing it here changes the whole set of that robot: chest space hands (x forward,
y outwards, z up from the shoulder line), feet as ball x, y, yaw. Postures: art bible 4.
beat: frames per rock of the idle loop (144 must be a multiple), sway: how far it goes."""
STYLES = dict(
    volt={},
    ronin=dict(hip=(-.02, -.02, -.205), pel=(-54, 6, 0), chest=(-52, 11, 0), head=(-8, 6, 0), hL=(.52, .02, -.24), hR=(.26, .10, -.42), eR=(-.7, 1, -.4), gL=.55, feet=dict(L=(.42, .13, -12), R=(-.40, -.17, -74)), beat=72, sway=.7),
    halo=dict(hip=(.0, -.01, -.085), pel=(-34, 3, 0), chest=(-30, 5, 0), head=(-8, 2, 0), hL=(.42, .36, -.26), hR=(.30, .42, -.34), gL=.45, gR=.45, feet=dict(L=(.30, .11, -10), R=(-.26, -.14, -44)), heel=dict(L=20, R=30), beat=48, sway=.75),
    titan=dict(hip=(-.03, -.01, -.185), pel=(-24, 12, 0), chest=(-20, 24, 0), head=(-6, 4, 0), hL=(.44, .34, -.40), hR=(.34, .42, -.46), eL=(-.3, 1, -.7), eR=(-.4, 1, -.6), feet=dict(L=(.32, .26, -4), R=(-.28, -.29, -36)), beat=72, sway=1.25),
    viper=dict(hip=(-.04, -.03, -.265), pel=(-48, 14, 3), chest=(-46, 30, 5), head=(-6, 2, -4), hL=(.56, .14, .0), hR=(.34, .30, -.10), eL=(-.1, .8, -1), eR=(-.5, 1, -.6), gL=.45, gR=.45, feet=dict(L=(.42, .12, -8), R=(-.38, -.20, -60)), beat=36, sway=1.0),
    echo=dict(hip=(-.01, -.01, -.115), pel=(-40, 6, 0), chest=(-38, 12, 0), head=(-8, 6, 0), hL=(.44, .30, -.32), hR=(.30, .34, -.36), feet=dict(L=(.30, .12, -12), R=(-.30, -.16, -52)), heel=dict(L=12, R=26), beat=24, sway=.8),
    frost=dict(hip=(-.02, -.01, -.150), pel=(-22, 5, 0), chest=(-16, 12, 0), head=(-6, 6, 0), hL=(.50, .24, -.16), hR=(.46, .28, -.18), feet=dict(L=(.30, .20, -8), R=(-.28, -.23, -38)), beat=72, sway=.7),
    anubis=dict(hip=(-.02, -.02, -.105), pel=(-44, 2, 0), chest=(-40, 4, 0), head=(-10, 6, 0), hL=(.60, .14, -.14), hR=(.24, .42, -.42), eR=(-.7, 1, -.6), gL=.12, tL=(-10,), feet=dict(L=(.34, .12, -10), R=(-.30, -.16, -56)), beat=72, sway=.8),
    brass=dict(hip=(.03, -.01, -.165), pel=(-28, -6, 0), chest=(-24, -9, 0), head=(-6, 9, 0), hL=(.55, .40, -.18), hR=(.25, .55, -.38), eL=(-.15, 1, -.75), eR=(-.40, 1, -.6), feet=dict(L=(.30, .23, -4), R=(-.29, -.27, -42)), beat=48, sway=1.25, walk=(-4, -7), tread=1.45, guard=dict(hip=(-.02, -.012, -.205), pel=(-30, -5, 0), chest=(-22, -5, 0), head=(-6, 20, 0), hL=(.52, .235, -.065, 1), hR=(.45, .20, -.085, 1)), bow=.62, boot_z=1.16, round_z=1.26, lunge=.10),
    onyx=dict(hip=(-.05, -.02, -.235), pel=(-34, 18, 0), chest=(-28, 38, 2), head=(-8, -2, 0), hL=(.48, .44, -.26), hR=(.42, .50, -.34), eL=(-.3, 1, -.6), eR=(-.4, 1, -.6), gL=.35, gR=.35, feet=dict(L=(.38, .18, -4), R=(-.34, -.24, -48)), beat=48, sway=1.15),
)
