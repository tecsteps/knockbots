"""Her clips that are cooked on their own and put into the pack in place of the old ones, all others stay byte for byte. From art/anim:
    PYTHONPATH=../robots/echo KB_BODY=echo KB_ANIM_WORK=W python3 export_sigs.py ride OUT/echo_ride.glb        (KB_ONLY=idle,hit_high for single ones)
then in engine: build/clipcook NEW.kba OUT/echo_ride.glb OUT/echo_ride.json --robots 32 ; build/clipedit PACK PACK +idle=NEW.kba +hit_high=NEW.kba ..."""
OWN = dict(echo=['idle', 'hurt_add', 'hit_high', 'hit_mid', 'hit_low', 'hit_heavy'])
TIMING = {}
