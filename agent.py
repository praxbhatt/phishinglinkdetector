# agent.py
# The whole detector written as an INTELLIGENT AGENT.
# AI syllabus: Unit 1 - Intelligent Agents, Structure of Intelligent Agents.
#
# An agent: PERCEIVES its environment -> THINKS (decides) -> ACTS.
#   Percept   : the URL the user types
#   Sensor    : features.py + nlp.py (turn the URL into facts and numbers)
#   Brain     : Random Forest + Text Reader (learned, they decide together),
#               Neural Network (learned), Expert System (rules), Fuzzy Logic (risk level)
#   Actuator  : the answer shown on screen (Safe / Phishing + advice)
# Type: a LEARNING agent (its brain was learned from thousands of real examples),
#       it is also "model-based": it uses saved models, not just one fixed rule.

import os

import joblib
import pandas as pd

from expert_system import diagnose
from features import FEATURE_NAMES, extract_features, worrying_words
from fuzzy_logic import fuzzy_risk
from nlp import tokenize_url
from team import team_answer
from text_model import TEXT_MODEL_FILE, strongest_pieces

# PEAS = Performance, Environment, Actuators, Sensors (how we describe an agent)
PEAS = {
    "Performance": "catch phishing links, few false alarms (accuracy, confusion matrix)",
    "Environment": "URLs typed by the user (the web)",
    "Actuators": "the Safe / Phishing answer, confidence, risk level and advice on screen",
    "Sensors": "features.py (18 numbers), nlp.py (words) and text_model.py (the letters of the URL)",
}

# Warning-sign rules of thumb. They explain the answer and feed the fuzzy logic.
# The real decision is made by the model, not by these rules.
WARNING_RULES = {
    "length": lambda v: v > 100,
    "dot_count": lambda v: v >= 5,
    "has_at": lambda v: v == 1,
    "has_https": lambda v: v == 0,
    "digit_count": lambda v: v >= 15,
    "hyphen_count": lambda v: v >= 12,
    "path_depth": lambda v: v >= 6,
    "suspicious_word_count": lambda v: v >= 1,
    "php_page": lambda v: v == 1,
    "has_ip": lambda v: v == 1,
    "name_length": lambda v: v >= 20,
    "name_digits": lambda v: v >= 1,
    "name_hyphens": lambda v: v >= 1,
    "subdomain_count": lambda v: v >= 2,
    "common_ending": lambda v: v == 0,
    "free_hosting": lambda v: v == 1,
    "brand_lookalike": lambda v: v == 1,
    "well_known": lambda v: v == 0,
}


class PhishingAgent:
    def __init__(self, forest, text_model, neural_net=None):
        self.forest = forest           # learned brain 1: Random Forest
        self.text_model = text_model   # learned brain 2: text reader
        self.neural_net = neural_net   # learned brain 3: neural network (optional, only a second opinion)

    def perceive(self, url):
        """SENSORS: read the URL and turn it into numbers and words."""
        values = dict(zip(FEATURE_NAMES, extract_features(url)))
        return {"url": url, "values": values,
                "tokens": tokenize_url(url), "suspicious_words": worrying_words(url)}

    def tree_path(self, values, tree_number=0):
        """EXPLANATION: the yes/no questions ONE tree of the forest asked for this URL,
        from the top of the tree down to its answer (a learned IF-THEN rule)."""
        tree = self.forest.estimators_[tree_number].tree_
        node, steps = 0, []
        while tree.children_left[node] != -1:            # -1 means we reached a leaf (an answer)
            name = FEATURE_NAMES[tree.feature[node]]
            limit = tree.threshold[node]
            goes_left = values[name] <= limit
            steps.append(f"Is {name} <= {limit:.1f}?  ({name} = {values[name]})  → {'yes' if goes_left else 'no'}")
            node = tree.children_left[node] if goes_left else tree.children_right[node]
        counts = tree.value[node][0]
        answer = "PHISHING" if counts[1] > counts[0] else "SAFE"
        return steps, answer

    def think(self, percept):
        """BRAIN: ask every AI technique for its opinion."""
        features = pd.DataFrame([percept["values"]], columns=FEATURE_NAMES)
        answer = team_answer(self.forest, self.text_model, [percept["url"]]).iloc[0]
        chance = float(answer["team"])                   # the final answer (see team.py)
        asked_reader = percept["values"]["well_known"] == 0
        votes = [int(tree.predict(features.values)[0]) for tree in self.forest.estimators_]
        nn_chance = float(self.neural_net.predict_proba(features)[0][1]) if self.neural_net else None
        signs = [name for name, rule in WARNING_RULES.items() if rule(percept["values"][name])]
        return {
            "chance": chance,
            "forest_chance": float(answer["forest"]),
            "text_chance": float(answer["text"]) if asked_reader else None,
            "text_pieces": strongest_pieces(self.text_model, percept["url"]) if asked_reader else [],
            "tree_votes": votes,
            "nn_chance": nn_chance,
            "expert": diagnose(percept["url"]),
            "signs": signs,
            "fuzzy": fuzzy_risk(chance, len(signs)),
            "tree_path": self.tree_path(percept["values"]),
        }

    def act(self, thoughts):
        """ACTUATOR: decide what to tell the user. The Random Forest and the text reader decide
        together (they scored best in tests); the other techniques explain and double-check."""
        is_phishing = thoughts["chance"] >= 0.5
        confidence = thoughts["chance"] if is_phishing else 1 - thoughts["chance"]
        advice = ("Do not open this link or type a password on it."
                  if is_phishing else "This link looks normal. Still, stay careful with passwords.")
        return {"is_phishing": is_phishing, "confidence": confidence * 100, "advice": advice}

    def run(self, url):
        """One full agent cycle: perceive -> think -> act."""
        percept = self.perceive(url)
        thoughts = self.think(percept)
        action = self.act(thoughts)
        return percept, thoughts, action


def load_agent():
    """Build the agent from the saved models (run train.py, text_model.py and neural_network.py first)."""
    forest = joblib.load("model.pkl")["model"]
    neural_net = joblib.load("nn_model.pkl") if os.path.exists("nn_model.pkl") else None
    return PhishingAgent(forest, joblib.load(TEXT_MODEL_FILE), neural_net)


if __name__ == "__main__":
    agent = load_agent()
    for test_url in ["https://www.linkedin.com/feed/", "http://192.168.1.1/login@bank", "https://paypa1.com/login"]:
        percept, thoughts, action = agent.run(test_url)
        print(test_url)
        print(f"   perceive: {percept['values']}  words: {percept['suspicious_words']}")
        reader = "not asked" if thoughts["text_chance"] is None else f"{thoughts['text_chance'] * 100:.1f}%"
        print(f"   think:    both together {thoughts['chance'] * 100:.1f}% phishing, text reader {reader}, "
              f"forest {thoughts['forest_chance'] * 100:.1f}% "
              f"({sum(thoughts['tree_votes'])}/{len(thoughts['tree_votes'])} trees), "
              f"neural net {thoughts['nn_chance'] * 100:.1f}%, expert: {thoughts['expert']['verdict']}, "
              f"fuzzy risk {thoughts['fuzzy']['score']} {thoughts['fuzzy']['label']}")
        print(f"   act:      {'PHISHING' if action['is_phishing'] else 'SAFE'} "
              f"({action['confidence']:.1f}%) - {action['advice']}\n")
