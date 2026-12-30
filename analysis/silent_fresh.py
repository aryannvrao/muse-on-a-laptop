"""Kill test 6: fresh planted slips (pairs 15 to 22 by length, never looked at) with the old frame; with a frame that claims a mistake: argument `one`. usage: silent_fresh.py build|step [one]"""
import sys
import silent_room as R, silent_real as RR
ONE = "This function contains exactly one mistake. Write it again with the mistake corrected."
if __name__ == "__main__":
    import muse_cpu as M
    if sys.argv[2:] == ["one"]: RR.go(M, "fresh1one", R.pairs()[14:22], dict(fix=ONE))
    else: RR.go(M, "fresh1", R.pairs()[14:22], dict(fix=R.FIX))
