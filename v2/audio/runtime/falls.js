// Which part of a falling robot meets the floor when, and how hard. Made by audio/moves/tools/contacts.sh from the engine's own bodies and clips: do not edit, run it again after a
// change of a fall, a get-up or a robot's shape (engine/DESIGN.md 4j).
//   thrown, tripped: frame of the action.  launched: ticks after his feet are down.  ko, koThrown, koSunk: frame of the knockout.  koTripped, koLaunched: frames after he comes down.
//   per robot, in the order of the roster: frame, part, energy in percent.   F = the whole robot
const PART = { F: 'fall', b: 'body', h: 'head', a: 'arm', n: 'hand', k: 'knee', f: 'foot' }, ROSTER = ['volt', 'ronin', 'halo', 'titan', 'viper', 'echo', 'frost', 'anubis', 'brass', 'onyx']
const DATA = {
  thrown: '29n20 35f56 36k69|27f68 29f51 32b40|26b42 34f85|26k54 30f37 33n33 35f20|35f79|26b46 31n30 34k65|26f87 29b40 31f57 33k40|27f69 33n37 35k82|26n61 27f60 31f52 33k52|27n35 34f55 36n57',
  tripped: '19n26 26f34 31k61|12a41|13a37 19n43 26f85|6f24 12n40 19f39 24n24 26k38|12n42 27f79|13a39 18n41 23n29 26k66|12a42 19f38 23n38 25k52|12n42 18n39 27k88|6f24 11n48 18f34 23f38 26k37 27f19|12n43 26n34 28k52',
  launched: '4b66|3b74|5k31|3b89|3k62|3k62|3b92|3k68|3b86|3b83',
  ko: '20k31 25F68 29n32 31k40 36b44|34F74 43n29|23n35 25F54 34h56|16k35 24F43 35k38|27F54 41h31|24F58|36F100 44b48|36k42 42F74|27F46 34k43 38h40|18k31 22n25 27F53 31n27 36k38',
  koTripped: '0F50 2n26 4f30 9f25|-4a33 -1F49 3b48 14k32 18k33|-1F45 3b48 7n22 10h33 16f45|-3a30 1F44 5f29 8n22 12f36 21f28 29n31 41f27 44k35|-3n31 -1F38 2a32 6n23 14b49 25f35 35k35 41n25|-3n25 -1F44 6f32 8n24 10b56 14k40 16f38 18k36 36f37|-9f24 -4a35 -1F49 3a31 7f28 9f33 15a25 24n25|-3n31 -1F45 6f29 9n23 11b55 14k35 19f42 21k36 45n28|-4n33 1F45 5f27 9n25 12a27 16h32 26f30|-3n32 -1F46 4a32 7n22 10n22 20k37',
  koLaunched: '0F68 3n27 10b42|0F70 4b59 14k33 18k33|0F70 6a29 8n30 10h35 14n25 16f45|3F43 8n37 11f36 13h27 21f29 29n32|0F70 7n27 14b49 25f36 35k35|0F69 7f50 8n36 10b53 13k40 16f38 18k36 36f37|0F69 4n71 7f37 15a25 16n22 24n25|0F69 6f38 9n27 11b55 14k35 18f42 21k36|1F70 5f41 9n27 11a26 16h32 26f30|0F69 4a32 19k37',
  koThrown: '2n29|3b49|1h28 8h28 14f31|2n29 4f28 7n22 10f24 19f24 28n32|5n22 13b43 17n22|5f30 7n23 8b48 15f27|1a27 6f28 8f24 23n25|3n29 4n29 10b46 17f27|1k34 4f26 14h27 24f31|1a31 3a30 9n22 16f32 18k30',
  koSunk: '3F45 7k34|6F37 43f31|6F23 15f29 19b44 24b50 34b53|3F31 7n22 10f24 19f24 28n32 40f28 43k36|13F43 24f41 34k35|6F32 10b44 16k30 37f33|5F24 8f24 23n25|6F28 11b46 17f28 19k31 29b46 44n31|1F25 5b42 14h27 24f31|2F42 5n24 8n22 10k32 16f32 31f28',
}
export const FALLS = Object.fromEntries(Object.entries(DATA).map(([k, all]) => [k, Object.fromEntries(all.split('|').map((one, i) => [ROSTER[i], [...one.matchAll(/(-?\d+)(\w)(\d+)/g)].map(([, at, p, e]) => [+at, PART[p], e / 100])]))]))
