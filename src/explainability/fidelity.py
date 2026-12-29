"""
v3.6: Explanation Fidelity Checker
Validates that explanations accurately represent model behavior.

Author: Nazlı Özgür
Date: December 2025
"""
import numpy as np
from scipy.stats import pearsonr


class FidelityChecker:
    """Validate explanation quality and model agreement."""
    
    def __init__(self, threshold=0.80):
        self.threshold = threshold
    
    def check_model_agreement(self, model1, model2, X_test):
        """
        Check agreement between two models (e.g., LightGBM vs Decision Tree).
        
        Returns:
            dict: Fidelity metrics
        """
        print("Checking Model Agreement Fidelity...")
        
        pred1 = model1.predict(X_test)
        pred2 = model2.predict(X_test)
        
        correlation, p_value = pearsonr(pred1, pred2)
        
        # Binary agreement (within 10% tolerance)
        tolerance = 0.1
        agreement = np.mean(np.abs(pred1 - pred2) / (np.abs(pred1) + 1e-8) < tolerance)
        
        results = {
            'correlation': correlation,
            'p_value': p_value,
            'binary_agreement': agreement,
            'passes_threshold': correlation >= self.threshold
        }
        
        print(f"   Correlation: {correlation:.4f}")
        print(f"   Agreement: {agreement:.2%}")
        print(f"   Status: {'PASS' if results['passes_threshold'] else 'FAIL'}")
        
        return results
    
    def check_shap_fidelity(self, predictions, shap_values, base_value, tolerance=1e-3):
        """
        Check that each prediction equals the base value plus its SHAP values.

        `predictions` must be on the scale the SHAP values explain, for example log-odds for many classifiers.
        Correlation is not used: it stays perfect when the base value is left out or wrong.
        Passing shows that the values add up. It does not show that the explanation is useful or right.
        """
        predictions, shap_values = np.asarray(predictions, dtype=float), np.asarray(shap_values, dtype=float)
        if shap_values.ndim != 2 or predictions.shape != (len(shap_values),):
            raise ValueError("Expected one prediction per row and one SHAP value per row and feature.")
        base_value = np.asarray(base_value, dtype=float)
        if base_value.size != 1 and base_value.shape != predictions.shape:
            raise ValueError("Expected one base value, or one per row in a plain list.")
        if not all(np.isfinite(x).all() for x in (predictions, shap_values, base_value)):
            raise ValueError("Predictions, SHAP values and the base value must be numbers.")
        error = np.abs(predictions - (base_value.reshape(-1) + shap_values.sum(axis=1)))
        return {
            'max_error': float(error.max()),
            'mean_error': float(error.mean()),
            'passes_threshold': bool(error.max() <= tolerance)
        }

    def check_explanation_stability(self, explainer, X, epsilon=0.01, n_trials=5):
        """
        Check robustness of explanations to input perturbations.
        
        Returns:
            dict: Stability metrics
        """
        print(f"\n Checking Explanation Stability (ε={epsilon})...")
        
        shap_original = explainer.shap_values(X)
        correlations = []
        
        for trial in range(n_trials):
            X_noisy = X + np.random.normal(0, epsilon, X.shape)
            shap_noisy = explainer.shap_values(X_noisy)
            
            corr, _ = pearsonr(shap_original.flatten(), shap_noisy.flatten())
            correlations.append(corr)
        
        avg_stability = np.mean(correlations)
        
        results = {
            'mean_stability': avg_stability,
            'std_stability': np.std(correlations),
            'min_stability': np.min(correlations),
            'passes_threshold': avg_stability >= 0.80
        }
        
        print(f"   Mean Stability: {avg_stability:.4f}")
        print(f"   Status: {'PASS' if results['passes_threshold'] else 'FAIL'}")
        
        return results


if __name__ == "__main__":
    print("Fidelity Checker Ready!")
    print("Use: checker = FidelityChecker()")
