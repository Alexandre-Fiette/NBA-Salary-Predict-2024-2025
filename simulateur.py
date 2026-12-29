"""Rejoue les modèles CatBoost dans l'application, sans installer CatBoost sur le serveur.

Un arbre CatBoost est symétrique : au même niveau, toutes les branches posent la même question. Les réponses
(oui = 1, non = 0) forment un nombre binaire, qui est le numéro de la feuille à lire.
"""
import json
import tempfile
from pathlib import Path

import numpy as np

KEYS = ('feature', 'border', 'leaf', 'bias')


def pack(model):
    """Un modèle CatBoost entraîné -> tableaux numpy (arbres × profondeur, arbres × feuilles)."""
    with tempfile.TemporaryDirectory() as folder:
        path = Path(folder) / 'model.json'
        model.save_model(str(path), format='json')
        raw = json.loads(path.read_text())
    trees, (scale, bias) = raw['oblivious_trees'], raw['scale_and_bias']
    depth = max(len(t['splits']) for t in trees)
    feature = np.zeros((len(trees), depth), dtype=np.int8)
    border = np.full((len(trees), depth), np.inf, dtype=np.float32)  # question absente : toujours non
    leaf = np.zeros((len(trees), 2 ** depth), dtype=np.float32)
    for i, tree in enumerate(trees):
        for j, split in enumerate(tree['splits']):
            feature[i, j], border[i, j] = split['float_feature_index'], split['border']
        leaf[i, :len(tree['leaf_values'])] = np.array(tree['leaf_values']) * scale
    return {'feature': feature, 'border': border, 'leaf': leaf, 'bias': np.float64(bias[0])}


def save(path, models):
    """models : {(saison, groupe): modèle CatBoost}"""
    np.savez_compressed(path, **{f'{season}_{k}_{name}': value for (season, k), model in models.items()
                                 for name, value in pack(model).items()})


def load(path, season):
    """Les modèles d'une saison, un par groupe de joueurs."""
    with np.load(path) as data:
        n = sum(name.startswith(f'{season}_') and name.endswith('_bias') for name in data.files)
        return [{name: data[f'{season}_{k}_{name}'] for name in KEYS} for k in range(n)]


def predict(model, X):
    """Estimation en part du plafond, pour chaque ligne de X (variables dans l'ordre de saisons.FEATURES)."""
    X = np.atleast_2d(np.asarray(X, dtype=np.float32))
    yes = X[:, model['feature']] > model['border']  # lignes × arbres × niveaux
    index = (yes * 2 ** np.arange(yes.shape[2])).sum(axis=2)
    return model['leaf'][np.arange(index.shape[1]), index].astype(float).sum(axis=1) + model['bias']
