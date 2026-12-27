### Bug fixes

- **The bull-off measures the right dart.** If you leave your dart in the board, as the official rules want for one beside the bull, the next player's dart now counts for the next player, with its own distance. It used to count for nobody: the scoreboard kept showing the distance of the first dart, and the next player had to throw again. So throw one dart each, a second one counts for whoever comes after you, and pull the darts when three are in the board. The practice caller calls nobody to the bull who has thrown already.
- **A dart that nobody threw no longer decides the bull-off.** Newer versions of Autodarts sometimes see a dart right after the takeout and take it back two seconds later. That one counted, in the bull-off with its distance and in every other game as a whole visit. Now it is forgotten, and you stay at the board.
- **A dart that bounces off is thrown again in the bull-off,** as the official rules want. It counted as a miss.
- **The bed and the distance of a bull-off no longer contradict each other.** If you put the bed of a dart right and the board keeps the spot it had misread, the bed counts and no distance shows.
- **The scoreboard marks the same leader as the game** when darts land beside the board: a dart in any bed leads, and two misses throw again.
- **The diagnostics keep the last five bull-offs,** with every dart as the board reported it and without names. If a distance still looks wrong, download them right after the bull-off.
- **Your highest visit in the bull-off shows with its last dart,** also when you go on throwing after the one that counted. It waited for the takeout.
