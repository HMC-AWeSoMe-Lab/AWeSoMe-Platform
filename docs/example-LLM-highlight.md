# Example: LLM-Based Toxicity Highlighting Intervention

As an example, we will show you how to implement an LLM-related intervention step by step. This example was built by a separate group of researchers who did not take part in building the platform. It needs an LLM server, so it is turned off by default; step 6 shows how to turn it on. This intervention takes in the whole conversation, the place that the participant is replying to, and the real-time text from the reply box and highlights any word or phrase that the LLM on our server thinks is toxic or is getting the conversation more intense in orange. The LLM will also give the reason for the highlighting in the tooltip. To limit the number of LLM calls, the draft is sent to the backend once the participant pauses typing for 0.3 seconds, and the LLM is called at most once every 0.5 seconds, and only if the draft has changed since the last call (both values can be changed: `debounce(..., 300)` in `static/js/events/eventSetup.js` and `MIN_LLM_CALL_INTERVAL_SECONDS` in `toxicityHighlight.py`).

## 1. Setting up a new file to write your intervention

We created an additional file called `toxicityHighlight.py` (located in `backend/services`) that calls the LLM from our server. We import `HighlightingIntervention` from `backend/interventions/highlighting.py` and `PopupIntervention` from `backend/interventions/popup.py` so we can build on them.

To pass in the text to our LLM, we imported the function `call_llama()` from `backend/services/callLlamaSCD.py`. This has the information for the LLM, which runs on our server. To use an LLM-powered intervention, make sure to switch this information to your server and LLM.

## 2. Writing the functions for your interventions

`toxicityHighlight.py` has a prompt that gives the LLM the conversation and the place the participant is replying to as context, and the text as participants type their comments. The LLM is then asked to flag items which it finds to be toxic and store them as a JSON object with `[{"phrase/word": "...", "reason": "..."}]`. An example of this would be `[{phrase: “You are ugly”, reason: “A direct personal insult attacking the recipient's physical appearance."}]`. This can then be used to tell the front end what should be highlighted. Additionally, the reason can be added to the tooltip. The toxicity highlighting also doesn’t overlap with other highlighting interventions.

## 3. Adding your intervention to the JSON files so that it can be displayed properly

We then added toxicity highlighting as a variant in `highlighting.js`. By defining highlights as `VARIANTS`, multiple highlight types can render at once. In the variant entry, the researcher can set a generic fallback tooltip label if the LLM's generated feedback does not work. The LLM-generated reasoning occurs on a separate path: each flagged phrase's specific reason is attached directly to its `[start, end, reason]` range in `get_payload()`, sent to the frontend as part of `highlight_indices`, and read directly by the tooltip code (`range.reason`) — which always takes priority over the variant's generic fallback text. So as long as `get_payload()` returns a reason for each range, no other change is needed to get that specific reasoning to display. If the LLM does not return a reason, the default logic the researcher selected will be displayed in its place.

```javascript
const VARIANTS = {
   ......
   toxicity: {
       cssClass:   'toxicity-word',
       hoverClass: 'toxicity-word-hover',
       label:      'Increase Toxicity/Tension',
       // Fallback only — in practice each highlight carries its own
       // `reason` string returned by the LLM (see showTooltip), which
       // always takes priority over this generic body text.
       body:       'This may increase tension in the conversation'
   },
};
```

If the researcher does not want an LLM-generated reason and instead wants a static reason like in the trigger word highlighting, they can add this above in the `label` and `body` sections.

## 4. Changing the appearance of your interventions (highlighting colors, for example) in the CSS files

In `ensureStyles()` (in `highlighting.js`), we can also choose the color of the toxicity highlight. If the researcher wants to change the color of their highlight, they would be able to just do it here. Below is an example of the toxicity highlighting:

![diagram](example-highlight.svg)

As you can see, the toxicity highlight is displayed on the screenshot. We also asked the LLM to avoid overlapping different kinds of highlights. If the researchers implement multiple highlighting interventions at the same time, different colors avoid user confusion by showing that they are highlighting for different reasons. Below is the code responsible for the highlighting colors in `ensureStyles()`.

```css
.highlights-container .toxicity-word {
    background-image: repeating-linear-gradient(to right, #fb8c00 0, #fb8c00 4px);  /* orange */
}
.highlights-container .toxicity-word.hovered {
    background-color: rgba(251, 140, 0, 0.18);
    ...
}
```

## 5. Combining other intervention types

Moreover, we combined the pop-up intervention in `toxicityHighlight.py`. When the participant tries to submit a comment with LLM-highlighted content in it, the pop-up window will show all the reasons that the LLM generated in the tooltips, and ask the participant to consider revising their post. We implemented this by importing the `PopupIntervention` to `toxicityHighlight.py` and writing a class inheriting from it. Please note that when a participant submits, only one blocking pop-up box is shown: the first one in the `INTERVENTIONS` list whose conditions are met. If you want the LLM-generated reasons to be shown instead of the trigger-words advice when a post contains both kinds of highlighted content, put `ToxicitySubmitPopupIntervention` above the trigger-words submit popup in the list (or remove the trigger-words one). All formats of the pop-up box follow the default format, so `toxicityHighlight.py` is the only place where we wrote code about this pop-up box.

## 6. Implementing your intervention in app.py

Finally, once the interventions have been created, we added them to the `INTERVENTIONS` list in `app.py`. In the released code these lines are commented out, because they need an LLM server. To turn the example on, make sure `call_llama()` points to your own LLM server, then uncomment the import at the top of `app.py` and the two entries in the list:

```python
from backend.services.toxicityHighlight import ContextualToxicityHighlightingIntervention, ToxicitySubmitPopupIntervention

INTERVENTIONS = [
   ...
   ContextualToxicityHighlightingIntervention(),
   ToxicitySubmitPopupIntervention(button_id="submit-comment", blocking=True),
]
```

To disable the example again, comment these lines out.