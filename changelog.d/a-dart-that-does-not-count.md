### Features

- **Delete a dart that does not count.** Somebody threw before their turn, or the board saw a dart that was none: tap it and then **Delete dart**. It scores for nobody, and the player at the board has another one instead. The dart can stay in the board, and pulling it alone does not end the visit.
  - **After the takeout, the scoreboard says who has a dart left,** such as *1 dart left for Alex*, with the button **Next: Kim** beside it. The caller says it once. If Kim has thrown already, delete that dart and tap the button: it counts as Kim's first.
  - **Also once the next player has thrown.** Until now, their first dart closed the way back to the visit before. Delete the darts of the next visit, and *Undo* is there again.
  - **A tap brings a deleted dart back** until the visit ends.
  - For automations there are the actions `homedarts.remove_dart` and `homedarts.bring_back_dart`, and the blueprint *Enter darts by voice* knows "Delete the last dart". An automation from it knows them after the update, with no change from you.
