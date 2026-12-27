### Bug fixes

- **A voice records nothing in the middle of a game any more when its board is set up again.** While Home Assistant loaded a board anew, such as after a change of its options, the caller took it for a board where nobody plays, and a voice that lacked a call could ask its engine for it right then. Now it waits until the board says whether a game goes on.
