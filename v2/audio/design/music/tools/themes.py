"""Three original eight-bar theme candidates per piece. The chosen one is developed in pieces.py."""
THEMES = {
 'neon_heights': dict(bpm=110, c=[          # round 2: rewritten for night: minor ninths, a low guitar tune
  ('Em C Am9 Bm Em C Am9 B7sus4,B7', 'B3:.5 E4:.5 F#4:1 G4:1.5 F#4:.5 | E4:3 _:1 | C4:.5 E4:.5 G4:1 B4:1.5 A4:.5 | F#4:3 _:1 | B3:.5 E4:.5 F#4:1 G4:1.5 B4:.5 | D5:1.5 B4:.5 G4:2 | A4:.5 B4:.5 C5:1 B4:1 A4:1 | F#4:2 D#4:2'),
  ('Am F Dm9 E7 Am F Dm9 E7', 'E4:1.5 D4:.5 C4:.5 B3:.5 A3:1 | C4:3 _:1 | F4:1.5 E4:.5 D4:.5 C4:.5 A3:1 | B3:3 _:1 | E4:1.5 D4:.5 C4:.5 D4:.5 E4:1 | A4:2 G4:1 E4:1 | F4:1 E4:.5 D4:1 C4:.5 D4:1 | B3:2 G#3:2'),
  # round 3: a whole tune over a driving minor bass, no floating ninths
  ('Am Am F G Am C Dm E7', 'A4:1.5 C5:.5 E5:2 | D5:1 C5:.5 B4:.5 A4:2 | F4:1.5 A4:.5 C5:2 | B4:1 A4:.5 G4:.5 B4:2 | A4:1.5 C5:.5 E5:2 | G5:1.5 E5:.5 C5:1 D5:1 | F5:1 E5:.5 D5:.5 A4:1 D5:1 | E5:3 _:1'),
  ('Am Am F G Am Am Dm E7', 'E5:.75 E5:.75 D5:.5 C5:.5 D5:.5 A4:1 | _:.5 A4:.5 C5:.5 D5:.5 E5:2 | F5:.75 F5:.75 E5:.5 D5:.5 E5:.5 C5:1 | D5:3 _:1 | E5:.75 E5:.75 D5:.5 C5:.5 D5:.5 A4:1 | _:.5 A4:.5 C5:.5 E5:.5 G5:2 | F5:.75 F5:.75 E5:.5 D5:1 F5:1 | E5:3 _:1'),
  ('Am F C G Am F Dm E7', 'E5:3 D5:.5 C5:.5 | C5:3 A4:1 | G4:2 C5:1 E5:1 | D5:4 | E5:3 D5:.5 C5:.5 | A5:3 G5:1 | F5:1 E5:1 D5:1 C5:1 | B4:2 E5:2'),
  ('Bm9 G A F#m7 Bm9 G Em9 F#7', 'F#4:.75 F#4:.75 F#4:.5 E4:1 D4:1 | B3:3 _:1 | E4:.75 E4:.75 E4:.5 D4:1 C#4:1 | A3:3 _:1 | F#4:.75 F#4:.75 F#4:.5 A4:1 B4:1 | D5:2 B4:1 A4:1 | G4:.75 G4:.75 F#4:.5 E4:1 D4:1 | C#4:2 A#3:2')]),
 'sunset_shrine': dict(bpm=96, c=[         # round 2: one two-bar hook, said three times
  ('Dm Bb C Am Dm Bb Gm,A Dm', 'D5:1 A5:2 G5:1 | F5:1 G5:.5 F5:.5 D5:2 | C5:1 G5:2 F5:1 | E5:1 F5:.5 E5:.5 C5:2 | D5:1 A5:2 G5:1 | F5:1 G5:.5 F5:.5 D5:2 | Bb4:1 D5:1 E5:1 C#5:1 | D5:3 _:1'),
  ('Dm Bb F C Dm Bb Gm,A7sus4 Dm', 'A4:1 D5:2 C5:.5 D5:.5 | F5:1.5 D5:.5 C5:1 D5:1 | A4:1 C5:2 A4:.5 C5:.5 | G4:3 A4:1 | A4:1 D5:2 F5:.5 G5:.5 | A5:1.5 G5:.5 F5:1 D5:1 | G5:1 F5:.5 D5:.5 E5:1 C5:1 | D5:4'),
  ('Dm C Bb C Dm F Gm A', 'D5:1 A5:1.5 G5:.5 F5:.5 E5:.5 | G5:1 E5:1 C5:2 | D5:1 F5:1.5 E5:.5 D5:.5 C5:.5 | G4:1 C5:1 E5:2 | D5:1 A5:1.5 G5:.5 A5:.5 C6:.5 | A5:3 F5:1 | G5:1 F5:.5 D5:.5 F5:.5 G5:.5 F5:1 | E5:4')]),
 'ironworks': dict(bpm=96, c=[             # round 2: a work song for men's voices, or the guitar riff itself
  ('Dm Dm F,C Dm Bb F Gm,A Dm', 'A3:1 A3:1 G3:.5 F3:.5 G3:1 | A3:2 D3:2 | F3:1 F3:1 E3:.5 D3:.5 C3:1 | D3:3 _:1 | Bb3:1 Bb3:1 A3:.5 G3:.5 F3:1 | A3:3 _:1 | G3:1 F3:.5 E3:.5 E3:1 C#3:1 | D3:3 _:1'),
  ('Dm Eb Dm Eb,D5 Dm Gm Gm,A Dm', 'D3:1.5 F3:.5 A3:2 | G3:1.5 F3:.5 Eb3:2 | D3:1.5 F3:.5 A3:1 Bb3:1 | G3:1 Eb3:1 D3:2 | D3:1.5 F3:.5 A3:2 | Bb3:1.5 A3:.5 G3:2 | G3:1 Bb3:1 A3:1 C#3:1 | D3:3 _:1'),
  ('D5 D5 D5 C5,D5 D5 D5 F5,G5 D5', 'D4:.5 D4:.25 F4:.5 D4:.25 G4:.5 Ab4:.5 G4:.5 F4:.5 D4:.5 | D4:.5 D4:.25 F4:.5 D4:.25 C4:.5 D4:2 | D4:.5 D4:.25 F4:.5 D4:.25 G4:.5 Ab4:.5 A4:.5 C5:.5 A4:.5 | G4:.5 F4:.5 C4:.5 D4:2.5 | D4:.5 D4:.25 F4:.5 D4:.25 G4:.5 Ab4:.5 G4:.5 F4:.5 D4:.5 | A4:.5 A4:.25 C5:.5 A4:.25 G4:.5 A4:2 | C5:.5 C5:.25 A4:.5 F4:.25 G4:.5 Bb4:.5 A4:.5 G4:.5 F4:.5 | D4:4'),
  ('Dm Dm Bb C Dm Dm Gm A', 'D4:1 D4:.5 F4:.5 D4:2 | A4:1 G4:.5 F4:.5 D4:2 | Bb3:1 D4:.5 F4:.5 G4:2 | E4:1 F4:.5 E4:.5 C4:2 | D4:1 D4:.5 F4:.5 D4:2 | A4:1 C5:.5 A4:.5 D5:2 | D5:1 C5:.5 Bb4:.5 G4:2 | A4:3 _:1'),
  ('Dm Bb Gm A Dm Bb Eb A', 'D4:3 F4:1 | Bb4:3 A4:1 | G4:2 D4:2 | E4:4 | D4:3 F4:1 | Bb4:3 C5:1 | Bb4:2 G4:2 | A4:3 _:1')]),
 'earthrise': dict(bpm=112, kit='wide', lead=('horn', -12), c=[
  ('D A/C# Bm G D/F# G Em7 A', 'A4:2 D5:1 E5:1 | C#5:3 A4:1 | B4:2 D5:1 F#5:1 | D5:3 B4:1 | A4:1 D5:1 F#5:1 A5:1 | B5:2 A5:1 G5:1 | F#5:1.5 G5:.5 F#5:1 D5:1 | E5:4'),
  ('C D Em Bm C D G Em', 'E5:3 B4:1 | F#5:3 D5:1 | G5:2 A5:1 B5:1 | F#5:4 | E5:3 G5:1 | A5:3 F#5:1 | B5:1 A5:1 G5:1 F#5:1 | E5:4'),
  ('D F#m G A Bm G Em A', 'A4:1.5 B4:.5 D5:2 | C#5:1.5 A4:.5 F#4:2 | B4:1.5 D5:.5 G5:2 | F#5:1.5 E5:.5 E5:2 | F#5:1 D5:1 B4:1 F#5:1 | G5:2.5 F#5:.5 D5:1 | E5:1 G5:1 B5:1.5 A5:.5 | A5:4')]),
 'earthrise_wide': dict(bpm=112, c=[       # round 3: sixteen bars, long landing notes, one rhythm throughout
  ('Em Em C C G G D D Em Em C C Am Am B7sus4 B', 'E4:2 F#4:1 G4:1 | B4:4 | C5:2 B4:1 G4:1 | E4:4 | G4:2 A4:1 B4:1 | D5:4 | A4:2 D5:1 E5:1 | F#5:4 | E4:2 F#4:1 G4:1 | B4:4 | C5:2 D5:1 E5:1 | G5:4 | E5:2 D5:1 C5:1 | A4:4 | B4:2 C5:1 B4:1 | D#5:4'),
  ('Em Em D D C C G D Em Em D D C C D Em', 'E4:2 B4:2 | G4:4 | F#4:2 D5:2 | A4:4 | G4:2 E5:2 | C5:4 | B4:2 D5:2 | A4:4 | E4:2 B4:2 | G4:4 | F#4:2 D5:2 | A4:4 | G4:2 E5:2 | C5:2 D5:2 | F#5:2 E5:1 D5:1 | E5:4'),
  ('Em D/F# G A C D Em Em Em D/F# G A C D Em Em', 'E4:3 G4:1 | F#4:3 A4:1 | B4:3 D5:1 | C#5:4 | C5:3 E5:1 | D5:3 B4:1 | G4:2 F#4:2 | E4:4 | E4:3 G4:1 | F#4:3 A4:1 | B4:3 D5:1 | E5:4 | G5:3 E5:1 | F#5:3 D5:1 | E5:2 D5:2 | B4:4')]),
 'lost_circuit': dict(bpm=100, c=[          # round 2: the first phrase returns unchanged
  ('Am Am F G Am C D Em', 'A4:1 C5:.5 D5:.5 E5:2 | G5:1 E5:.5 D5:.5 E5:2 | A4:1 C5:.5 D5:.5 F5:1 E5:.5 C5:.5 | D5:3 B4:1 | A4:1 C5:.5 D5:.5 E5:1 A5:1 | G5:1.5 E5:.5 C5:2 | D5:1 E5:.5 F#5:.5 A5:1 F#5:1 | E5:4'),
  ('Dm7 Am Dm7 Am Dm7 Am Bm7b5,E Am', 'F5:1.5 E5:.5 D5:1 A4:1 | C5:3 _:1 | F5:1.5 E5:.5 D5:1 A5:1 | E5:3 _:1 | F5:1.5 E5:.5 D5:1 A4:1 | C5:2 E5:2 | D5:1 F5:1 E5:1 G#4:1 | A4:3 _:1')]),
 'menu': dict(bpm=100, c=[                  # round 2
  ('Cm Ab Eb Bb Cm Ab Fm G', 'G4:.5 C5:.5 D5:.5 Eb5:1.5 D5:.5 C5:.5 | C5:1.5 Bb4:.5 Ab4:2 | G4:.5 C5:.5 D5:.5 Eb5:1.5 F5:.5 Eb5:.5 | D5:3 _:1 | G4:.5 C5:.5 D5:.5 Eb5:1.5 D5:.5 C5:.5 | G5:1.5 F5:.5 Eb5:2 | F5:1 Eb5:.5 D5:.5 C5:1 Ab4:1 | B4:2 D5:2'),
  ('Cm Cm Ab Bb Cm Eb Fm,G Cm', 'C4:.75 Eb4:.75 F4:.5 G4:2 | _:.5 G4:.5 Bb4:.5 G4:.5 F4:1 Eb4:1 | C4:.75 Eb4:.75 F4:.5 Ab4:2 | _:.5 Ab4:.5 G4:.5 F4:.5 D4:2 | C4:.75 Eb4:.75 F4:.5 G4:1 C5:1 | Bb4:1.5 G4:.5 Eb4:2 | F4:.75 G4:.75 Ab4:.5 G4:1 D4:1 | C4:3 _:1'),
  ('Ab Eb/G Fm Cm Ab Eb/G Bb Cm', 'C5:2 Eb5:1 C5:1 | Bb4:3 _:1 | Ab4:1 C5:1 F5:1.5 Eb5:.5 | G4:3 _:1 | C5:2 Eb5:1 F5:1 | G5:2 Eb5:1 Bb4:1 | D5:1.5 C5:.5 Bb4:1 F4:1 | C5:3 _:1')]),
 'select': dict(bpm=108, kit='funk', lead=('guitar', 0), c=[
  ('Em A7 Em C,D Em A7 C B7', 'E5:.75 E5:.75 D5:.5 B4:.5 D5:.5 E5:1 | G5:.75 E5:.75 D5:.5 C#5:2 | E5:.75 E5:.75 D5:.5 B4:.5 D5:.5 G5:1 | E5:.75 D5:.75 C5:.5 D5:2 | B5:.75 B5:.75 A5:.5 G5:1 E5:1 | A5:.75 G5:.75 E5:.5 C#5:2 | E5:.75 G5:.75 E5:.5 C5:1 D5:1 | D#5:1 F#5:1 B4:2'),
  ('Em G C D Em Am C B7', '_:.5 B4:.5 E5:.5 F#5:.5 G5:1 E5:1 | _:.5 G5:.5 F#5:.5 E5:.5 D5:1 B4:1 | _:.5 C5:.5 E5:.5 G5:.5 B5:1.5 A5:.5 | F#5:3 _:1 | _:.5 B4:.5 E5:.5 F#5:.5 G5:1 B5:1 | A5:1 G5:.5 E5:1.5 C5:1 | E5:1 D5:.5 C5:1 D5:.5 E5:1 | D#5:3 _:1'),
  ('Em Em C,D Em Em G A,B7 Em', 'E5:.5 G5:.5 A5:.25 G5:.5 E5:.75 D5:.5 B4:.5 D5:.5 | E5:1.5 B4:.5 D5:1 E5:1 | G5:.5 E5:.5 D5:.25 E5:.5 D5:.75 C5:.5 A4:.5 B4:.5 | B4:3 _:1 | E5:.5 G5:.5 A5:.25 B5:.5 A5:.75 G5:.5 E5:.5 G5:.5 | B5:1.5 D6:.5 B5:1 G5:1 | A5:.5 G5:.5 E5:.5 C#5:.5 D#5:.5 F#5:.5 A5:.5 B5:.5 | E5:3 _:1')])}
if __name__ == '__main__':
    from engine import melody, chord
    for p, d in THEMES.items():
        for i, (c, m) in enumerate(d['c']):
            bars = m.split('|'); assert len(bars) == len(c.split()) and len(bars) in (8, 16), (p, i)
            for j, (b, cs) in enumerate(zip(bars, c.split())):
                s = sum(eval(w.split(':')[1]) for w in b.split()); assert abs(s - 4) < 1e-6, (p, i, j, s); cl = cs.split(',')
                for t, n, dur, _ in melody(b):
                    pcs = chord(cl[int(t // 2) if len(cl) > 1 else 0])[2]
                    if t % 1 == 0 and dur >= 1 and n % 12 not in pcs: print(p, i, 'bar', j + 1, 'beat', t, 'midi', n, 'outside', cl)
