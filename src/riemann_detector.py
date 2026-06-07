import numpy as np
import pandas as pd
from sklearn.ensemble import IsolationForest
from sklearn.preprocessing import StandardScaler

try:
    from pyriemann.estimation import Covariances
    from pyriemann.tangentspace import TangentSpace
    PYRIEMANN_OK = True
except ImportError:
    PYRIEMANN_OK = False

class RiemannEarlyWarning:
    def __init__(self, window_size=10, stride=5, contamination=0.05):
        self.window_size = window_size
        self.stride = stride
        self.contamination = contamination
        self.is_fitted = False
        if PYRIEMANN_OK:
            self.cov_estimator = Covariances(estimator="lwf")
            self.tangent_space = TangentSpace(metric="riemann")
        self.scaler = StandardScaler()
        self.detector = IsolationForest(contamination=contamination, random_state=42)

    def _sliding_windows(self, X):
        windows = []
        for i in range(0, len(X) - self.window_size + 1, self.stride):
            windows.append(X[i:i + self.window_size])
        return np.array(windows)

    def _extract_features(self, X_windows):
        if PYRIEMANN_OK:
            try:
                X_riem = np.transpose(X_windows, (0, 2, 1))
                cov = self.cov_estimator.fit_transform(X_riem)
                return self.tangent_space.fit_transform(cov)
            except:
                pass
        feats = []
        for w in X_windows:
            f = np.concatenate([w.mean(axis=0), w.std(axis=0), w.max(axis=0) - w.min(axis=0)])
            feats.append(f)
        return np.array(feats)

    def fit_baseline(self, df_normal, sensor_cols):
        X = df_normal[sensor_cols].fillna(0).values
        X_windows = self._sliding_windows(X)
        feats = self._extract_features(X_windows)
        feats_scaled = self.scaler.fit_transform(feats)
        self.detector.fit(feats_scaled)
        scores = self.detector.score_samples(feats_scaled)
        self.threshold_ = np.percentile(scores, self.contamination * 100)
        self.is_fitted = True
        self.sensor_cols = sensor_cols
        return self

    def predict(self, df_stream):
        X = df_stream[self.sensor_cols].fillna(0).values
        X_windows = self._sliding_windows(X)
        if len(X_windows) == 0:
            return pd.DataFrame()
        feats = self._extract_features(X_windows)
        feats_scaled = self.scaler.transform(feats)
        raw_scores = self.detector.score_samples(feats_scaled)
        deviation = np.clip((self.threshold_ - raw_scores) / (abs(self.threshold_) + 1e-9) * 50 + 50, 0, 100)
        return pd.DataFrame({
            "Pencere_ID": np.arange(len(deviation)),
            "Erken_Uyari_Skoru": deviation.round(2),
            "Alarm": raw_scores < self.threshold_,
            "Raw_Score": raw_scores.round(4),
        })

def simulate_sensor_from_stoppage(df_stop, unit_uid, n_points=500):
    np.random.seed(42)
    t = np.linspace(0, 100, n_points)
    base = np.column_stack([
        np.sin(t * 1.0) + np.random.normal(0, 0.1, n_points),
        np.sin(t * 1.5) + np.random.normal(0, 0.1, n_points),
        np.sin(t * 2.0) + np.random.normal(0, 0.1, n_points),
        np.sin(t * 0.8) + np.random.normal(0, 0.1, n_points),
    ])
    anomali_baslangic = int(n_points * 0.85)
    uzunluk = n_points - anomali_baslangic
    base[anomali_baslangic:, 0] += np.linspace(0, 1.5, uzunluk)
    base[anomali_baslangic:, 1] *= np.linspace(1, 2.5, uzunluk)
    base[anomali_baslangic:, 3] += 0.5 * np.sin(t[anomali_baslangic:] * 15)
    df = pd.DataFrame(base, columns=["Sicaklik", "Basinc", "X_Eksen", "Motor_Akimi"])
    df["zaman_idx"] = np.arange(n_points)
    df["is_anomali"] = df["zaman_idx"] >= anomali_baslangic
    return df