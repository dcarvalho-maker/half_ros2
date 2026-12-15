# HALF’s first nonverbal grammar

HALF should understand a person in their own language. It replies with its eyes, a few notes, a pause and, when empty, the way it holds its body. It never needs a speaking voice. The goal is to make the mule predictable and considerate to people, other mules and the group they accompany.

![Companion panel during reunion](pack.jpg)

## Making room for one another

Someone slows down on the way home. The others could keep walking. Instead they wait. HALF lowers its body and looks back. A few notes rise and then leave a silence. There is room for a reply.

Cooperation helps us get a job done. Conviviality asks how people and machines might share a place and a rhythm, even when there is no job to do. This is the question behind HALF as a platform for physical AI. A recognisable companion can feel like another presence, with a manner of its own. That feeling belongs to the person encountering it. We make no claim that the machine feels it too.

We hope affection can encourage care. If a hinge wears out, repair it. If the chassis changes, let the familiar welcome survive. The [Tempo file](../examples/tempo.json) carries five small responses between simulations. It holds no conversations, visitor identities or behavioural history. Try changing the body while keeping the character. Ask a person whether they recognise the same companion, and whether they would prefer it to keep quiet.

## Try a conversation

Enable sound in the local console. Send one event at a time while the simulated mule is still.

```bash
ros2 topic pub --once /companion/event std_msgs/msg/String "{data: 'bonjour'}"
ros2 topic pub --once /companion/event std_msgs/msg/String "{data: 'pack.wait'}"
ros2 topic pub --once /companion/event std_msgs/msg/String "{data: 'pack.reunited'}"
ros2 topic echo --once /companion/state
```

The application accepts UTF-8. [The adapter](../src/half_sim/half_sim/companion.py) recognizes a small set of greetings, thanks and goodnight phrases in several languages. A language system can supply canonical event IDs directly. Unknown input asks for clarification. There is no microphone, speech recognition, general translation, population tracking or identity inference. The simulator accepts only specific complete phrases for stopping and standing. No spoken or written phrase authorises travel.

## When HALF uses its whole body

In **Drive → Companion**, try typing **Wait for me!** or **Attends-moi !** and press Enter. The keyboard's own dictation can fill this field. The page maps a limited set of phrases to local events. Only the event ID reaches the simulator. The person's words never become a motion reference. A waiting expression at rest is a social cue. There is no automated detection of anyone falling behind.

| Body | The same intention, adapted to the mechanism |
| --- | --- |
| [4 wheels](https://www.halfplatform.com/ros2/lab?lang=en&model=v20) | Common lift turns the four suspension arms and compensating carriers. Small opposing steering angles and wheel roll accompany the dip. The lowest pose is 100 mm below neutral. |
| [3 wheels, bare](https://www.halfplatform.com/ros2/lab?lang=en&model=v33base) | Lift turns the three suspension links. The steering arm keeps its heading to avoid simulated yaw at rest. The lowest pose is 30 mm below neutral. The original bag model stays loaded. |
| [4 arms](https://www.halfplatform.com/ros2/lab?lang=en&model=v20b4) | The arms open within their one-sided bounds by up to 27° with compensating wheel roll. The deck stays at its designed height. |

The [posture model](../src/half_sim/half_sim/posture.py) requires rest, a level base, sufficient charge and no payload or work module. It checks the current geometry, locks, contact flags, requests and faults. A blocked gesture is discarded. Clearing a fault or unloading the deck does not start an old gesture. The signal lights keep priority. The model approximates rolling from the wheel offset and changes in arm reach. It ignores scrub, contact forces, reaction torques and actuator energy. A low pose stays within the linkage limits. Ground contact by the chassis is outside the simulation.

### Stop and stand up

**Stop !** in Companion immediately cancels travel authority, the simulated delivery and any active job. It captures the current lift. A transfer in progress is interrupted. After at least 180 ms at rest, an eligible model eases down or opens its arms. It stays there until **Stand up** or **Debout**. Repeated stops hold the pose. A loaded, tilted, fixed or faulted mule remains stopped without a gesture. Standing clears only this social hold once the neutral pose is restored. Other interlocks stay active. A fresh drive command is required. The ordinary **Stop** in the drive panel cancels motion without requesting a posture.

This is a simulator interaction with no emergency-stop function. The companion cannot release a controller halt. Test only on a separate simulation domain.

```bash
ros2 topic pub --once /companion/event std_msgs/msg/String "{data: 'Stop !'}"
ros2 topic echo --once /companion/joint_states
ros2 topic echo --once /joint_states
ros2 topic pub --once /companion/event std_msgs/msg/String "{data: 'Debout'}"
```

Use `/companion/joint_states` for a **separate visual model only**. It contains the joint names and display positions, including passive links. The web viewers read the same pose in `/companion/state.body.joints` and fall back to ordinary joints when this map is empty. The simulator keeps its own feedback in `/joint_states` and targets in `/half/reference`. Never feed the display stream into a controller or merge both streams into one TF tree.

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

The response sentence is **attention → interpretation → outcome → quiet**. Send an outcome only when the corresponding subsystem reports it. At rest an event has a short hold and returns to idle. The current controller overrides social cues during motion, rejected motion, a wall block or a latched hold. Its held state is a red bar. Sound is opt-in. The console triggers motifs on sequence changes and does not repeat a held signal. A new event stops any playing custom score. A short built-in motif already playing may finish. No motif is an alarm or evidence that a person has been detected.

[Rendering library](../src/half_sim/web/companion.js) includes 23 paired 12 × 12 eye expressions, 18 short sounds and two new group motifs. The leading end gets the eyes. White is the default, amber indicates energy and red denotes a fault or hold. The opposite end is reserved for movement signals. The library includes edge bars at rest, a horizontal moving band, three braking bars and orange turn sweeps. The web viewers draw the eyes on the leading deck face and in the control panel. The virtual tail shows three bars for the brief stop cue or a held fault. Other patterns remain design references. Physical lights and speaker hardware remain open.

The output JSON contains `version`, `seq`, `event`, `eyes`, `sound`, `lead`, `tail`, `brake`, `elapsed_s`, `duration_s`, `body` and optional `signature` and `character` fields. `body` reports `profile`, `style`, `phase`, `reason`, `active`, `held`, `available`, normalised `depth`, `lift_m` and the `joints` map. De-duplicate seq within a session. A complete group interaction needs a trusted source for group membership and event timing. Future work includes quiet zones, interruption of all built-in audio on alerts, consent, accessibility without sound or colour, and a comprehension test across languages. Ask participants what they think happened before telling them the intended meaning. Treat confusion with warnings as a failed trial.

## Draw and score an event

[Open the editor](https://www.halfplatform.com/ros2/studio?lang=en) · [Try the listening exercise](CONTRIBUTIONS.md) · [Read the validator](../src/half_sim/half_sim/signature.py)

A signature is a short data score for one social event. Start with [an editable example](../examples/welcome.json). Version 1 has seven required fields and selects a gesture by event. Version 2 adds one required field, `gesture`. See [a complete waiting gesture](../examples/with_me.json). A signature carries no URLs, executable code, speech, motor actions, user identities or volume settings.

| Field | Format |
| --- | --- |
| `version` | `half.signature/1` or `half.signature/2` |
| `name` | 1–36 printable characters with at least one non-space character |
| `event` | `hello`, `pack.wait`, `pack.reunited`, `pack.rest` or `done` |
| `frames` | Four poses. Each contains 12 rows of left eye followed by 12 rows of right eye, top to bottom. Each row is a 12-bit integer from 0 to 4095, bit 11 on the left. |
| `notes` | Eight integer MIDI notes from 48 through 84. Zero means a rest. |
| `tempo` | 60–160 integer BPM. Each pose holds for one beat. Each note is an eighth note. |
| `wave` | `sine` or `triangle` |
| `gesture` | Version 2 only. Choose `bow`, `listen`, `wait`, `play`, `rest`, `proud` or `still` for eyes and sound alone. |

The local HTTP console accepts the same data as the editor. On a running ROS simulator publish one JSON string to `/companion/signature`. Watch `/companion/result` for acceptance. Only then send the event to `/companion/event`. For example, start the default simulator and run the following in a second sourced shell at the project root.

```bash
python3 - <<'PY'
from pathlib import Path
import json
import subprocess
score = json.loads(Path("examples/welcome.json").read_text())
subprocess.run(["ros2", "topic", "pub", "--once", "/companion/signature",
                "std_msgs/msg/String", json.dumps({"data": json.dumps(score)})], check=True)
PY
ros2 topic pub --once /companion/event std_msgs/msg/String "{data: 'pack.reunited'}"
```

The next matching event includes the score in `/companion/state` with an empty built-in sound ID. A later accepted score replaces that event's entry for this process only. Restart the simulation to restore all defaults. An invalid signature leaves the previous entry intact. Never map a score to a safety function. The built-in movement and alert states take priority and the tail indication remains independent. A sequence interrupted by motion requires a fresh social event.

A language model may help a designer translate an intention into this format. The built-in brief uses a public example, stays local until someone copies it and makes no external requests. A person imports the response, inspects it, tests it with and without sound and chooses whether to apply it. Format validation cannot establish what people perceive.

## Keep a character through a repair

Open **Character** next to **My signature**. The built-in example is **Tempo**. Its five responses share a musical family. The reunion has the most movement. Waiting leaves the longest pauses. Pick a response, edit it in the studio, reopen **Character** and replace that one response. Rename the companion, then choose **Export all 5**. Editing the current drawing or applying a single score leaves the stored collection untouched until you explicitly replace a response.

On another model, choose **Import all 5**. Check the five entries and choose **Apply all five responses**. Return to **Drive → Companion**. A valid collection replaces the five responses for this simulator session together. Import alone changes the editable draft. The editor can undo recent changes to the collection while open, and stores the latest valid draft locally when available. Save an exported copy before clearing browser data.

The [example file](../examples/tempo.json) uses exactly three fields. `version` is `half.character/1`. `name` is a printable, non-blank, 1–36 character name. `signatures` holds exactly one valid score for each of the five social events. Submit the whole object on `/companion/signature` as in the example above, substituting `examples/tempo.json`. Use compact UTF-8 JSON. The ROS decoder allows 4,096 characters for a single score and 16 KiB for a character. The local HTTP limit is 16 KiB including the input envelope. Check `/companion/result` for `accepted: true` and `event: character`. A malformed set, a repeated event, an invalid entry or an extra field rejects the entire set. An edit takes effect on the next cue. The current phrase keeps its original score.

For a review, keep the score and ask two independent questions. Did the gesture convey the intended relationship? Could anyone have mistaken it for permission to approach, cross or start? Document both answers and change any ambiguous cue.
