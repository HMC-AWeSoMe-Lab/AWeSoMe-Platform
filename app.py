from flask import *
from backend.convo_manager.convo_manager import get_convo, display_convo, get_reply_id, get_convo_depth_css, get_trajectory_summary
from backend.mode_assignment import add_intervention
from config import active_adapter
from backend.database.database import insert_posts, update_latest_interaction_id, dump_payloads_db, insert_trial_mode, insert_questionnaire_response, insert_triggered_intervention
from backend.interventions.base import DEFAULT_TRIGGER_REASON
from backend.interventions.interventionHelpers import *
from backend.interventions.popup import PopupIntervention
from backend.interventions.feedbackBox import feedbackBoxIntervention
from backend.interventions.highlighting import HighlightingIntervention
from backend.interventions.interventionHelpers import *
# Optional LLM-based example (needs a local LLM server, see docs/example-LLM-highlight.md):
#from backend.services.toxicityHighlight import ContextualToxicityHighlightingIntervention, ToxicitySubmitPopupIntervention
import os
import json
import re

 
# Initialize your interventions here !
 
# Initialize your interventions here!
# The default list only uses the three built-in intervention types
# (feedback box, highlighting, popup), so the platform runs without
# any external services.

INTERVENTIONS = [
    # Feedback box: appears above the reply box when the participant clicks "reply"
    feedbackBoxIntervention(
        trigger_event="onClick",
        text_func=lambda text: "Consider being more constructive!",
        button_id="reply-btn",
        parent_id="reply-box",
        relation="above",
        width="100%"
    ),
    # Highlighting: underlines trigger words while the participant types
    HighlightingIntervention(
        highlight_func=default_highlight_logic
    ),
    # Popup: opens when the participant clicks "See more" in the feedback box
    PopupIntervention(
        trigger_event="onClick",
        text_func=default_popup_logic,
        button_id="feedback-button-above"
    ),
    # Blocking popup: on submit, asks the participant to revise if the draft contains trigger words
    PopupIntervention(
        trigger_event="onClick",
        text_func=submit_check_logic,
        button_id="submit-comment",
        blocking=True
    ),

    # --- Optional: LLM-based toxicity highlighting (Section 4.4 example) ---
    # Requires an OpenAI-compatible LLM server at localhost:30000.
    # Uncomment these two entries and the import at the top to enable.
    # See docs/example-LLM-highlight.md.
    #
    # ContextualToxicityHighlightingIntervention(),
    # ToxicitySubmitPopupIntervention(button_id="submit-comment", blocking=True),
]
 
# PRIORITY TODOs:
# COMPLETED: interventions now only run if interaction_ID is associated with TREATMENT group (mode == 1)
# TODO: ensure popup text is logged in database, along with feedback box text.
# TODO: comb through all JS files and delete obsolete code, along with deleting obsolete python files
# TODO: better document data entry patterns across files, needs a more intuitive writeup
# TODO: find out how we could enable popupOnSubmit to not actually submit the comment until a certain button is pressed
 
 
 
# Initializes app as an instance of Flask
app = Flask(__name__)
 
# need secret key to use session stuff
app.secret_key = os.urandom(24)
 
 
# Cache to store conversations by ID
convo_cache = {}
 
 
def is_treatment():
    return session.get('mode') == 1

def get_or_create_convo():
    convo_id = session.get('convo_id')
    if convo_id and convo_id in convo_cache:
        print(f"📖 Resuming existing conversation: {convo_id}")
        return convo_cache[convo_id]

    print(f"🆕 Loading new conversation")
    convo = get_convo()
    convo_cache[convo.id] = convo
    session['convo_id'] = convo.id
    return convo

def get_or_create_interaction_id():
    """
    Give each participant one interaction ID for their whole visit.
    Created the first time they reach any page, then reused, so that
    questionnaires, chat logs and the trial mode all share the same ID.
    It is cleared in /done (session.clear()), so the next participant
    gets a new one.
    """
    if 'interaction_id' not in session:
        session['interaction_id'] = update_latest_interaction_id()
    return session['interaction_id']
 
BASE_DIR = os.path.dirname(os.path.abspath(__file__))
settings_path = os.path.join(BASE_DIR, 'static', 'settings.json')

# Grabs current settings from settings.json
with open(settings_path, "r") as file:
    settings = json.load(file)
    placeholder_text = settings["commentBox"]["placeholderText"]
    submit_button_text = settings["commentBox"]["submitButtonText"]
    # Intervention toggles — edit these in static/settings.json
    reading_timer_enabled = settings["toggleable_features"]["readingTimerEnabled"]
    min_comment_length = settings["toggleable_features"]["minCommentLength"]
    reply_to_anywhere = settings["toggleable_features"].get("replyToAnywhere", True)
    # instructionEnabled toggles the whole Instruction page (route)
    instruction_enabled = settings["toggleable_features"].get("instructionPageEnabled", True)
    # trajectorySummaryBoxEnabled toggles just the trajectory summary box within the page;
    # the box is only ever shown if a summary actually exists for the conversation
    trajectory_summary_box_enabled = settings["toggleable_features"].get("trajectorySummaryBoxEnabled", True)
    welcome_page_enabled = settings["toggleable_features"].get("welcomePageEnabled", True)
    # entryQuestionnaireEnabled is only meaningful if welcomePageEnabled is True
    entry_questionnaire_enabled = welcome_page_enabled and settings["toggleable_features"].get("entryQuestionnaireEnabled", True)
    exit_page_enabled = settings["toggleable_features"].get("exitPageEnabled", True)
    # exitQuestionnaireEnabled is only meaningful if exitPageEnabled is True
    exit_questionnaire_enabled = exit_page_enabled and settings["toggleable_features"].get("exitQuestionnaireEnabled", True)

@app.route('/')
def root():
    if welcome_page_enabled:
        return redirect(url_for('welcome'))
    if instruction_enabled:
        return redirect(url_for('instruction'))
    return redirect(url_for('index'))

@app.route('/welcome', methods=['GET'])
def welcome():
    if not welcome_page_enabled:
        if instruction_enabled:
            return redirect(url_for('instruction'))
        return redirect(url_for('index'))
    get_or_create_interaction_id()
    return render_template('welcome.html', entry_questionnaire_enabled=entry_questionnaire_enabled)

@app.route('/instruction', methods=['GET'])
def instruction():
    if not instruction_enabled:
        return redirect(url_for('index'))

    get_or_create_interaction_id()
    convo = get_or_create_convo()
    summary = get_trajectory_summary(convo)

    # Only show the trajectory summary box if a summary exists for this conversation
    # AND the box is toggled on in settings.json. If no summary exists, it never shows.
    show_trajectory_summary = bool(summary) and trajectory_summary_box_enabled

    return render_template(
        'instruction.html',
        trajectory_summary=summary,
        show_trajectory_summary=show_trajectory_summary
    )

@app.route('/ending', methods=['GET'])
def ending():
    if not exit_page_enabled:
        return redirect(url_for('done'))
    if not session.get('has_commented'):
        return redirect(url_for('index'))
    return render_template('ending.html', exit_questionnaire_enabled=exit_questionnaire_enabled)
 
@app.route('/chat', methods=['POST', 'GET'])
def index():
    if 'mode' not in session:
        session['mode'] = add_intervention()
        print(f"🎲 New user assigned to mode: {session['mode']} ({'Treatment' if session['mode'] == 1 else 'Control'})")
    else:
        print(f"📋 Existing user in mode: {session['mode']} ({'Treatment' if session['mode'] == 1 else 'Control'})")

    get_or_create_interaction_id()
    convo = get_or_create_convo()

    reply_list = display_convo(convo)

    all_text = " ".join(utt.text for utt in convo.iter_utterances() if utt.text)
    word_count = len(re.findall(r'\w+', all_text))
    reading_seconds = max(10, (word_count / 1000) * 60)

    return render_template(
        'index.html',
        reply_list=reply_list,
        placeholder_text=placeholder_text,
        reply_id=get_reply_id(),
        convo_depth=get_convo_depth_css(reply_list),
        submit_button_text=submit_button_text,
        reading_seconds=reading_seconds,
        reading_timer_enabled=reading_timer_enabled,
        min_comment_length=min_comment_length,
        reply_to_anywhere=reply_to_anywhere,
        has_commented=session.get('has_commented', False)
    )
 
 
@app.route('/interventions', methods=['POST'])
def get_all_interventions():
    if not is_treatment():
        return jsonify([])
 
    data = request.get_json() or {}
    convo = convo_cache.get(session.get('convo_id'))
 
    results = []
 
    for intervention in INTERVENTIONS:
        try:
            result = intervention.update(
                convo=convo,
                trigger_event=data.get("triggerEvent"),
                text=data.get("text"),
                latest_id=data.get("latestID"),
                current_timestamp=data.get("currentTimestamp"),
                button_id=data.get("buttonID"),
                click_count=data.get("clickCount", 0)
            )
            if result is not None:
                results.append(result)

                # Record that this intervention fired, for research analysis.
                # This works for any current or future intervention type: it only
                # relies on the generic "type"/"reason" keys in the payload, with
                # graceful fallbacks if a custom intervention doesn't set them.
                insert_triggered_intervention(
                    interaction_id=data.get("latestID"),
                    intervention_type=result.get("type", intervention.__class__.__name__),
                    trigger_reason=result.get("reason", DEFAULT_TRIGGER_REASON),
                    content=result.get("html") or json.dumps(result),
                    current_timestamp=data.get("currentTimestamp"),
                    trigger_event=result.get("triggerEvent", data.get("triggerEvent")),
                )
        except ValueError as e:
            error_message = f"Intervention Configuration Error: {str(e)}"
            print(f"❌ {error_message}")
            return jsonify({"error": error_message, "interventionError": True}), 400
        except Exception as e:
            error_message = f"Unexpected intervention error: {str(e)}"
            print(f"❌ {error_message}")
            return jsonify({"error": error_message, "interventionError": True}), 500
 
    return jsonify(results)
 
 
@app.route('/comment', methods=['POST'])
def submit_comment():
    data = request.get_json()
    comment = data.get('comment')
 
    convo_id = session.get('convo_id')
    convo = convo_cache.get(convo_id)
 
    if comment:
        session['has_commented'] = True
        session.modified = True
        # Save the comment the participant actually posted.
        insert_posts('FINISH', get_or_create_interaction_id(),
                     data.get('currentTimestamp'), current_text=comment)
        print(f"Comment: {comment}")
        html_snippets = display_convo(convo, comment_content=[comment])
        new_comment_html = html_snippets[-1]
        return jsonify({'html': new_comment_html})
 
    return jsonify({'error': 'No comment'})
 
@app.route('/reply_style', methods=['GET'])
def reply_style():
    convo_id = session.get('convo_id')
    convo = convo_cache.get(convo_id)
 
    return jsonify({'convoDepth': get_convo_depth_css(display_convo(convo))})
 
 
@app.route('/get_id', methods=['GET'])
def get_next_interaction_id():
    # Return this participant's existing ID instead of creating a new
    # one on every chat-page load (refreshing used to create a new ID).
    interaction_id = get_or_create_interaction_id()
    return jsonify({'interaction_id': interaction_id})
 
 
@app.route('/start', methods=['POST'])
def start():
    data = request.get_json()
    latest_id = data.get('id')
    action_type = data.get('actionType')
    current_timestamp = data.get('currentTimestamp')
 
    insert_posts(action_type, latest_id, current_timestamp)
 
    if latest_id and action_type and current_timestamp:
        print(f"latest_id: {latest_id}")
        print(f"action_type: {action_type}")
        print(f"current_timestamp: {current_timestamp}")
        return jsonify({"Complete": latest_id})
 
    return "Error", 400
 
 
@app.route('/reply_action', methods=['POST'])
def reply_action():
    data = request.get_json()
    latest_id = data.get('id')
    action_type = data.get('actionType')
    current_timestamp = data.get('currentTimestamp')
    button_id = data.get('buttonID')
 
    insert_posts(action_type, latest_id, current_timestamp, payload=button_id)
 
    if latest_id and action_type and current_timestamp:
        return jsonify({"Complete": latest_id})
    return "Error", 400
 
 
@app.route('/dump_payload', methods=['POST'])
def dump_payload():
    data = request.get_json()
    dump_payloads_db(data)
 
    if data:
        return jsonify({"Complete": data})
    return "Error", 400
 
 
@app.route('/mode', methods=['GET', 'POST'])
def get_group():
    if 'mode' not in session:
        session['mode'] = add_intervention()
 
    print("mode: " + str(session.get('mode')))
 
    user_mode = session['mode']
    print("is_treatment result: " + str(is_treatment()))
 
    if request.method == 'POST':
        # Record the group assignment only once per participant
        # (it used to add a row every time the chat page was refreshed).
        if not session.get('trial_mode_logged'):
            insert_trial_mode(get_or_create_interaction_id(), user_mode)
            session['trial_mode_logged'] = True
 
    print(f"User assigned to mode: {user_mode} ({'Treatment' if user_mode == 1 else 'Control'})")
 
    data = {'mode': user_mode}
    return jsonify(data)
 
@app.route('/submit_questionnaire', methods=['POST'])
def submit_questionnaire():
    data = request.get_json()
    if not data:
        return jsonify({'error': 'No data'}), 400

    questionnaire = data.get('questionnaire')
    responses = data.get('responses', {})
    current_timestamp = data.get('currentTimestamp')
    interaction_id = get_or_create_interaction_id()

    if not questionnaire or not responses:
        return jsonify({'error': 'Missing questionnaire or responses'}), 400

    for question_name, answer in responses.items():
        insert_questionnaire_response(
            interaction_id=interaction_id,
            questionnaire=questionnaire,
            question_name=question_name,
            answer=str(answer),
            current_timestamp=current_timestamp
        )

    print(f"📋 Stored {len(responses)} response(s) for '{questionnaire}' questionnaire (interaction_id={interaction_id})")
    return jsonify({'ok': True, 'stored': len(responses)})




@app.route('/done', methods=['GET'])
def done():
    session.clear()
    return "<h2 style='font-family:Lato,sans-serif;text-align:center;margin-top:4rem;'>You're all done! You may now close this tab.</h2>"
 


if __name__ == '__main__':
    app.run(debug=True, port=5001, use_reloader=False)