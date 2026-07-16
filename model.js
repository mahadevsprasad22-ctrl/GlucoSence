(function (root, factory) {
    const api = factory();
    if (typeof module !== 'undefined' && module.exports) {
        module.exports = api;
    }
    root.Model = api;
}(typeof globalThis !== 'undefined' ? globalThis : this, function () {
    function predictDiabetes(values) {
        const [pregnancies, glucose, bp, skin, insulin, bmi, dpf, age] = values;

        const riskScore =
            (pregnancies / 17) * 0.1 +
            (glucose / 200) * 0.35 +
            (bp / 120) * 0.15 +
            (skin / 60) * 0.05 +
            (insulin / 200) * 0.05 +
            (bmi / 40) * 0.2 +
            (dpf / 2) * 0.05 +
            (age / 100) * 0.05;

        const probability = Math.min(0.98, Math.max(0.08, riskScore));
        const isHighRisk = probability > 0.55;

        return {
            probability: probability * 100,
            isHighRisk,
            label: isHighRisk ? 'High Risk' : 'Low Risk',
            message: isHighRisk
                ? 'High risk of diabetes detected.'
                : 'Low risk of diabetes detected.'
        };
    }

    return { predictDiabetes };
}));
