// Which part of a falling robot meets the floor when, and how hard. Made by audio/moves/tools/contacts.sh from the engine's own bodies and clips: do not edit, run it again after a
// change of a fall, a get-up or a robot's shape (engine/DESIGN.md 4j).
//   thrown, tripped: frame of the action.  launched: ticks after his feet are down.  ko, koThrown, koSunk: frame of the knockout.  koTripped, koLaunched: frames after he comes down.
//   per robot, in the order of the roster: frame, part, energy in percent.   F = the whole robot
const PART = { F: 'fall', b: 'body', h: 'head', a: 'arm', n: 'hand', k: 'knee', f: 'foot' }, ROSTER = ['volt', 'ronin', 'halo', 'titan', 'viper', 'echo', 'frost', 'anubis', 'brass', 'onyx']
const DATA = {
  thrown: '26f32 29a31 31n33 34f26 37k29|34f27|30b41 31a23 34f52|31n42 35k30 38n23 39k28|30b44 34k33 35f25|31b44 33f47|27f42 34n24 37k33|26n42 29a25 31f48 33k66|26n51 35f48 38k46|31n39 36k27 41n24 43k30',
  tripped: '11n49 18f28 22f25 26f27 29k29|12a41 26f27|13a37 19b38 23a23 26f53|5f25 12n42 19f38 23n42 27k30 30n23 31k28|12n42 22b43 26k33 27f25|13a39 23b44 25f47|12a42 19f33 26n23 29k33|12n42 18n44 21a24 24f46 25k67|6f23 11n47 18n48 27f48 30k46|12n43 23n39 28k28 33n24 35k30',
  launched: '3b86 5n37|3b70|4k33|3k62|4k32|3k62|3b81|3k54|2b91 4n21|3b85 5n37',
  ko: '20k30 26F56 30n32|21n25 34F71 39h30 44n34|24F60 26n28 35a30 38h51|28F70 32n32 34a33|26F55 39h39|24F57 32h47 37n28|34F100 38n49 39k43 43n28|36k42 39n60 42F71|16k36 26F45 29n25 32k40 38h40|27F48 36k35',
  koTripped: '-4a34 0F57 5f29 8k31|-4a33 -1F48 2b55 14k37 18k33|-1F45 2b48 5a24 9h33 15f36 17f44|-2F51 3n39 5f30 8n24 12f37 21f29 29n33 42f28 44k36|-3n31 -1F36 2a32 6n23 13f36 20k32 25f34 43n28|-3a30 -1F44 2b46 14k41 16f38 18k39|-9f24 -4n31 -1F49 3a31 7f28 9f33 14f24 15a26 24n25|-3n31 -1F45 1b44 5n30 9n28 12n34 14k33 19f39|-4n33 0F46 2n38 5f28 10n25 16h31 26f30|-3n32 -1F46 4a29 19k38',
  koLaunched: '0F74 3n35 9k32|0F70 14k37 18k33|0F70 4b47 6a28 9h34 15f44|0F72 3n86 5f38 8n40 11f38 21f31 29n33|0F70 7n27 13f36 15n24 20k31 25f35|0F69 8n33 10b50 13k40 16f38 18k38 32n28|0F69 4n69 7f36 15a26 16n22 24n25|0F70 2a28 5n27 6f32 9h30 14k33 19f41|0F70 3n53 5f40 9n28 16h32 25f30|0F69 5n28 19k38',
  koThrown: '2n25|3b30|2n24 8h28 14f31|2n30 7n23 10f25 20f25 28n33|2a24 5n22 12b43|12k31 15f27|1a27 6f29|3n30 5f26 8n23|1h31 4f27 14h27 24f30|1a32 3a30 18k31',
  koSunk: '3F23 8k31 11f24|16F32 43f31|4F24 8h28 17k37|3F38 7n23 10f25 19f25 28n33 40f29 43k37|3F29 15f26 24f41|8F25 12k31 16f25 37f35|4F25 8f24 39f27|7F24 26f30 45n30|1F36 14h27 24f30|3F40 9n22 11k31 16f32 18k31 46f37',
}
export const FALLS = Object.fromEntries(Object.entries(DATA).map(([k, all]) => [k, Object.fromEntries(all.split('|').map((one, i) => [ROSTER[i], [...one.matchAll(/(-?\d+)(\w)(\d+)/g)].map(([, at, p, e]) => [+at, PART[p], e / 100])]))]))
