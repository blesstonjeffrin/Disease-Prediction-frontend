"""
Pure Python Classifier Implementations
To bypass scikit-learn compilation dependencies on Windows/Python 3.14.5.
"""

import math
import random
import json

class PureDecisionTree:
    def __init__(self, max_depth=10):
        self.max_depth = max_depth
        self.tree = None

    def fit(self, X, y):
        # X: list of lists of binary features (0/1), y: list of class strings
        self.tree = self._build_tree(X, y, depth=0)

    def _entropy(self, y):
        counts = {}
        for label in y:
            counts[label] = counts.get(label, 0) + 1
        entropy = 0.0
        n = len(y)
        if n == 0:
            return 0.0
        for label in counts:
            p = counts[label] / n
            entropy -= p * math.log2(p)
        return entropy

    def _split_data(self, X, y, feature_idx):
        left_X, left_y = [], []
        right_X, right_y = [], []
        for row, label in zip(X, y):
            if row[feature_idx] == 1:
                right_X.append(row)
                right_y.append(label)
            else:
                left_X.append(row)
                left_y.append(label)
        return left_X, left_y, right_X, right_y

    def _build_tree(self, X, y, depth):
        if not y:
            return None
        if len(set(y)) == 1:
            return {'type': 'leaf', 'value': y[0]}
        if depth >= self.max_depth or len(X[0]) == 0:
            counts = {}
            for label in y:
                counts[label] = counts.get(label, 0) + 1
            most_common = max(counts, key=counts.get)
            return {'type': 'leaf', 'value': most_common}

        best_gain = -1
        best_feature = None
        current_entropy = self._entropy(y)
        num_features = len(X[0])

        for feature_idx in range(num_features):
            left_X, left_y, right_X, right_y = self._split_data(X, y, feature_idx)
            if not left_y or not right_y:
                continue
            p_left = len(left_y) / len(y)
            p_right = len(right_y) / len(y)
            gain = current_entropy - (p_left * self._entropy(left_y) + p_right * self._entropy(right_y))
            if gain > best_gain:
                best_gain = gain
                best_feature = feature_idx

        if best_feature is None or best_gain <= 0:
            counts = {}
            for label in y:
                counts[label] = counts.get(label, 0) + 1
            most_common = max(counts, key=counts.get)
            return {'type': 'leaf', 'value': most_common}

        left_X, left_y, right_X, right_y = self._split_data(X, y, best_feature)
        return {
            'type': 'node',
            'feature': best_feature,
            'left': self._build_tree(left_X, left_y, depth + 1),
            'right': self._build_tree(right_X, right_y, depth + 1)
        }

    def predict_row(self, row, node):
        if node['type'] == 'leaf':
            return node['value']
        val = row[node['feature']]
        if val == 1:
            return self.predict_row(row, node['right'])
        else:
            return self.predict_row(row, node['left'])

    def predict(self, X):
        return [self.predict_row(row, self.tree) for row in X]

    def to_dict(self):
        return {'max_depth': self.max_depth, 'tree': self.tree}

    def from_dict(self, d):
        self.max_depth = d['max_depth']
        self.tree = d['tree']


class PureRandomForest:
    def __init__(self, n_estimators=10, max_depth=10):
        self.n_estimators = n_estimators
        self.max_depth = max_depth
        self.trees = []
        self.classes = []

    def fit(self, X, y):
        self.classes = list(sorted(list(set(y))))
        n_samples = len(X)
        n_features = len(X[0])

        self.trees = []
        # Seed for reproducibility
        rng = random.Random(42)
        for _ in range(self.n_estimators):
            boot_indices = [rng.randint(0, n_samples - 1) for _ in range(n_samples)]
            X_boot = [X[idx] for idx in boot_indices]
            y_boot = [y[idx] for idx in boot_indices]

            tree = PureDecisionTree(max_depth=self.max_depth)
            tree.fit(X_boot, y_boot)
            self.trees.append(tree)

    def predict_proba(self, X):
        prob_dist = []
        for row in X:
            votes = {}
            for tree in self.trees:
                pred = tree.predict_row(row, tree.tree)
                votes[pred] = votes.get(pred, 0) + 1
            
            row_probs = []
            for c in self.classes:
                row_probs.append(votes.get(c, 0) / self.n_estimators)
            prob_dist.append(row_probs)
        return prob_dist

    def predict(self, X):
        probas = self.predict_proba(X)
        preds = []
        for prob in probas:
            max_idx = prob.index(max(prob))
            preds.append(self.classes[max_idx])
        return preds

    def to_dict(self):
        return {
            'n_estimators': self.n_estimators,
            'max_depth': self.max_depth,
            'classes': self.classes,
            'trees': [t.to_dict() for t in self.trees]
        }

    def from_dict(self, d):
        self.n_estimators = d['n_estimators']
        self.max_depth = d['max_depth']
        self.classes = d['classes']
        self.trees = []
        for t_dict in d['trees']:
            t = PureDecisionTree()
            t.from_dict(t_dict)
            self.trees.append(t)


class PureNaiveBayes:
    def __init__(self):
        self.classes = []
        self.class_priors = {}
        self.feature_probs = {}

    def fit(self, X, y):
        self.classes = list(sorted(list(set(y))))
        n_samples = len(y)
        n_features = len(X[0])

        for c in self.classes:
            c_count = y.count(c)
            self.class_priors[c] = c_count / n_samples
            
            X_c = [X[i] for i in range(n_samples) if y[i] == c]
            n_c = len(X_c)
            
            self.feature_probs[c] = []
            for f_idx in range(n_features):
                f_count = sum(row[f_idx] for row in X_c)
                p = (f_count + 1) / (n_c + 2)
                self.feature_probs[c].append(p)

    def predict_row_proba(self, row):
        posteriors = {}
        for c in self.classes:
            log_prob = math.log(self.class_priors[c])
            for f_idx, val in enumerate(row):
                p_feature = self.feature_probs[c][f_idx]
                if val == 1:
                    log_prob += math.log(p_feature)
                else:
                    log_prob += math.log(1 - p_feature)
            posteriors[c] = log_prob
        
        max_log = max(posteriors.values())
        exps = {c: math.exp(log_p - max_log) for c, log_p in posteriors.items()}
        sum_exps = sum(exps.values())
        probs = {c: val / sum_exps for c, val in exps.items()}
        
        return [probs.get(c, 0.0) for c in self.classes]

    def predict_proba(self, X):
        return [self.predict_row_proba(row) for row in X]

    def predict(self, X):
        preds = []
        for row in X:
            probs = self.predict_row_proba(row)
            max_idx = probs.index(max(probs))
            preds.append(self.classes[max_idx])
        return preds

    def to_dict(self):
        return {
            'classes': self.classes,
            'class_priors': self.class_priors,
            'feature_probs': self.feature_probs
        }

    def from_dict(self, d):
        self.classes = d['classes']
        self.class_priors = d['class_priors']
        self.feature_probs = d['feature_probs']
