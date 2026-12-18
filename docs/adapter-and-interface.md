# Adapter and Interface
Our adapter and interface work together to allow researchers to add in their own conversational data without having to edit other portions of the existing website code. This lowers the technical barrier of entry and allows for researchers to spend less time creating the website. To assist with this, our interface acts as an abstract class and the adapters inherit the functions from it. This structure allows for any type of conversation to be displayed.  Below is a diagram of the interface and adapter to show how they interact with one another: 

![diagram](AwesomePlatform.svg)

## Interface
The interface (`ConvoInterface` in `backend/convo_interface/interface.py`) is an abstract class with the required functions: `load()`, `get_conversation_ids()`, `get_conversation()`, `pick_conversation()`, `get_utterance()`, and `get_speaker()`. Every adapter must implement all of them; if one is missing, Python raises an error as soon as the adapter is created. The most important one is `pick_conversation()`: whenever a new participant arrives, the platform asks the adapter for a conversation to show, and the adapter decides which one to hand back (for example, always the same thread, a random one, or the next one in a fixed order). The other functions let the platform look inside a conversation: its utterances (the text of each comment) and the speakers who wrote them. The three classes, `conversation`, `speaker`, and `utterance`, set the basic structure and information needed to make the platform run properly. All classes have their required information, such as `id`, and optional information, which can be added as a metadata dictionary.

## Adapter

### Define an adapter

As a quick example, we have written out a `dummy_adapter` which you can find in `backend/adapters`. To test how the adapter and interface work, run `python -m backend.adapters.test_dummy` from the project root. First, we defined the `DummyAdapter` class, which inherits from the `ConvoInterface`. The conversation is stored as a Python list of dictionaries (`DUMMY_CONVERSATION` in `demo_data.py`) and passed to the adapter. We only wrote the required functions:

```python
def __init__(self, data: List[Dict])
def load(self)
def get_conversation_ids(self)
def get_conversation(self, convo_id: str)
def pick_conversation(self)
def get_utterance(self, convo_id: str, utt_id: str)
def get_speaker(self, speaker_id: str)
```

`__init__` stores the data, `load()` builds the speaker, utterance, and conversation objects, `get_conversation_ids()` returns the conversation ids, and `pick_conversation()` decides which conversation to show (the dummy adapter only has one conversation, so it returns it every time; the ConvoKit adapter picks one at random). `get_conversation()`, `get_utterance()`, and `get_speaker()` return a conversation, an utterance, or a speaker by its id.

If you would like to see more examples of how the interface and adapters are implemented, please check the `convokit_adapter` and the `demo_adapter` in `backend/adapters`. Both `dummy_adapter` and `demo_adapter` load conversations written directly in Python (in `demo_data.py`), while `convokit_adapter` loads a ConvoKit corpus. Where the data lives and what format it comes in (a ConvoKit corpus, a local file, a database, or an API) only matters inside the adapter; the rest of the platform never sees it.

### Using an adapter

Finally, once the adapter is written, researchers can load it through the `config.py` file. 

The first step is to load the adapter. In order to do this, import the adapter class you wrote from your adapter file. Below is an example:
```python
from backend.adapters.dummy_adapter import DummyAdapter
```
In this example the adapter file is `dummy_adapter` and the class is `DummyAdapter`

Next, if your conversation needs to be separately loaded from another file, you can do this here. If your conversation is not stored in a file, you can skip this step. Below is an example: 

```python
from backend.adapters.demo_data import DUMMY_CONVERSATION
```
In this example, the file is `demo_data` and the variable holding the conversation is `DUMMY_CONVERSATION`.

Following this you need to set your adapter as the active adapter. We use this so that the adapters can be easily switched. You **must** use the variable `active_adapter`. Below is an example:

```python
active_adapter = DummyAdapter(DUMMY_CONVERSATION)
```
The adapter being used here is `DummyAdapter` and the conversation is `DUMMY_CONVERSATION`. 

The last step is to load the adapter. You do not need to edit this line of code. 
 ```python
active_adapter.load()
```

Putting this together. The full example is: 
```python
from backend.adapters.dummy_adapter import DummyAdapter
from backend.adapters.demo_data import DUMMY_CONVERSATION
active_adapter = DummyAdapter(DUMMY_CONVERSATION)
active_adapter.load()
```

These few lines in `config.py` are the only place that needs to change when you switch to a different corpus or a different kind of source. Everything else in the platform works only with the conversation, utterance, and speaker classes.