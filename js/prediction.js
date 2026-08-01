const defaultProtocol = location.protocol === "file:" ? "http:" : location.protocol;
const defaultHost = location.hostname || "127.0.0.1";
window.DIABETES_API_URL = window.DIABETES_API_URL || `${defaultProtocol}//${defaultHost}:5000`;

window.Prediction = (() => {
  const apiFields = {
    pregnancies: "Pregnancies",
    glucose: "Glucose",
    bloodPressure: "BloodPressure",
    skinThickness: "SkinThickness",
    insulin: "Insulin",
    bmi: "BMI",
    pedigree: "DiabetesPedigreeFunction",
    age: "Age"
  };

  async function predict(data) {
    const payload = Object.fromEntries(
      Object.entries(apiFields).map(([frontendKey, apiKey]) => [apiKey, data[frontendKey]])
    );
    let response;
    try {
      response = await fetch(window.DIABETES_API_URL.replace(/\/$/, "") + "/predict", {
        method: "POST",
        headers: { "Content-Type": "application/json", "Accept": "application/json" },
        body: JSON.stringify(payload)
      });
    } catch (_) {
      throw new Error("The prediction service is unavailable. Start the backend or configure DIABETES_API_URL.");
    }

    const body = await response.json().catch(() => ({}));
    if (!response.ok) throw new Error(body.error || "The prediction service could not process this request.");
    if (typeof body.probability !== "number" || !["Positive", "Negative"].includes(body.prediction)) {
      throw new Error("The prediction service returned an invalid response.");
    }
    return { probability: body.probability, label: body.prediction, threshold: 0.5 };
  }

  return { predict };
})();