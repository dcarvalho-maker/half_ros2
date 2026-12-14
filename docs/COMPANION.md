# HALF’s first nonverbal grammar

HALF should understand a person in their own language. Its response is a look, a light or a little music. It never needs a speaking voice. The goal is to make the mule predictable and considerate to people, other mules and the group they accompany.

![Companion panel during reunion](pack.jpg)

## Try a conversation

Enable sound in the local console. Send one event at a time while the simulated mule is still.

```bash
ros2 topic pub --once /companion/event std_msgs/msg/String "{data: 'bonjour'}"
ros2 topic pub --once /companion/event std_msgs/msg/String "{data: 'pack.wait'}"
ros2 topic pub --once /companion/event std_msgs/msg/String "{data: 'pack.reunited'}"
ros2 topic echo --once /companion/state
```

The application accepts UTF-8. [The adapter](../src/half_sim/half_sim/companion.py) recognizes a small set of greetings, thanks and goodnight phrases in several languages. A language system can supply canonical event IDs directly. Unknown input asks for clarification. There is no microphone, speech recognition, general translation, population tracking or identity inference. A greeting does not establish authorization to move.

## From intent to response

| Situation | Event | Eyes and sound | What the person should infer |
|---|---|---|---|
| A member arrives | hello | One wink and a soft chirp | You have my attention. |
| A request begins | listening | Narrow, still eyes and one tick | I am listening. |
| Meaning is clear | understood | Two round eyes, two rising notes | I understood. No action promised yet. |
| Something is missing | clarify / confirm | Asymmetry and a rising tone | Please rephrase or confirm. |
| Task accepted or refused | accepted / declined | Nod or shake, ascending or descending pair | A separate system made the decision. |
| The group connects | pack.joined | Linked eyes and a two-note interval | We are together. |
| Someone falls behind | pack.wait | Patient gaze, two quiet pairs of taps | Attention is needed. A planner must separately decide whether to wait. |
| Everyone is back | pack.reunited | Smiling eyes, 330–392–494–659 Hz | The group is reunited. |
| Quiet time | pack.rest | Slowly dimming eyelids, descending four notes | The interaction is winding down. |
| A task finishes | done | A small bounce and a three-note cadence | The reported task completed. |
| Energy or effort | low / charging / effort / slip | Amber eyelids, soft hum or changing pulse | Check the status display. |
| Unexpected condition | unexpected / help / fault | Raised eyes, a knock or a cross | A person should check the situation. |

The response sentence is **attention → interpretation → outcome → quiet**. Send an outcome only when the corresponding subsystem reports it. At rest an event has a short hold and returns to idle. The current controller overrides social cues during motion, rejected motion, a wall block or a latched hold. Its held state is a red bar. Sound is opt-in. The console triggers motifs on sequence changes and does not repeat a held signal. Audio already playing may finish. No motif is an alarm or evidence that a person has been detected.

[Rendering library](../src/half_sim/web/companion.js) includes 23 paired 12 × 12 eye expressions, 18 short sounds and two new group motifs. The leading end gets the eyes. White is the default, amber indicates energy and red denotes a fault or hold. The opposite end is reserved for movement signals. The library includes edge bars at rest, a horizontal moving band, three braking bars and orange turn sweeps. The console currently renders eyes in the side panel. Physical lights, rear signal integration and speaker hardware remain open.

The output JSON contains `version`, `seq`, `event`, `eyes`, `sound`, `lead` and `tail`. De-duplicate seq within a session. A complete group interaction needs a trusted source for group membership and event timing. Future work includes quiet zones, interruption of audio on alerts, consent, accessibility without sound or colour, and a comprehension test across languages. Ask participants what they think happened before telling them the intended meaning. Treat confusion with warnings as a failed trial.
