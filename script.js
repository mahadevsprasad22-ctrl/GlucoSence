const form = document.getElementById('predictionForm');
const resultCard = document.getElementById('resultCard');
const predictionText = document.getElementById('predictionText');
const confidenceText = document.getElementById('confidenceText');
const confidenceBar = document.getElementById('confidenceBar');
const darkModeBtn = document.getElementById('darkModeBtn');
const submitBtn = form?.querySelector('button[type="submit"]');

let toastCount = 0;

const defaultState = () => {
    resultCard.classList.add('d-none');
    confidenceBar.style.width = '0%';
    confidenceBar.textContent = '';
    confidenceBar.className = 'progress-bar bg-primary';
};

const showToast = (message, type = 'info') => {
    const container = document.getElementById('toastContainer') || createToastContainer();
    const toastId = `toast-${toastCount++}`;
    const toast = document.createElement('div');
    toast.className = `toast align-items-center text-bg-${type} border-0 show`;
    toast.setAttribute('role', 'status');
    toast.innerHTML = `<div class="d-flex"><div class="toast-body">${message}</div><button type="button" class="btn-close btn-close-white me-2 m-auto" data-bs-dismiss="toast"></button></div>`;
    container.appendChild(toast);
    setTimeout(() => toast.remove(), 2800);
};

const createToastContainer = () => {
    const container = document.createElement('div');
    container.id = 'toastContainer';
    container.className = 'toast-container';
    document.body.appendChild(container);
    return container;
};

const setLoading = (isLoading) => {
    submitBtn?.classList.toggle('btn-loading', isLoading);
    submitBtn.innerHTML = isLoading
        ? '<span class="me-2"><i class="bi bi-arrow-repeat"></i></span> Predicting...'
        : '<i class="bi bi-activity"></i> Predict';
};

darkModeBtn?.addEventListener('click', () => {
    document.body.classList.toggle('dark');
    const icon = darkModeBtn.querySelector('i');
    icon.classList.toggle('bi-moon-fill');
    icon.classList.toggle('bi-sun-fill');
    showToast(document.body.classList.contains('dark') ? 'Dark mode enabled' : 'Dark mode disabled', 'secondary');
});

form?.addEventListener('submit', (event) => {
    event.preventDefault();

    const values = [
        Number(document.getElementById('pregnancies').value),
        Number(document.getElementById('glucose').value),
        Number(document.getElementById('bp').value),
        Number(document.getElementById('skin').value),
        Number(document.getElementById('insulin').value),
        Number(document.getElementById('bmi').value),
        Number(document.getElementById('dpf').value),
        Number(document.getElementById('age').value)
    ];

    const missing = values.some((value) => Number.isNaN(value) || value <= 0);
    if (missing) {
        predictionText.textContent = 'Please fill in all fields with valid values.';
        confidenceText.textContent = '';
        confidenceBar.style.width = '0%';
        confidenceBar.textContent = '';
        resultCard.classList.remove('d-none');
        resultCard.classList.add('border-danger');
        showToast('Please complete all fields before predicting.', 'danger');
        return;
    }

    setLoading(true);
    showToast('Reading input values and validating form...', 'info');

    window.setTimeout(() => {
        const prediction = window.Model.predictDiabetes(values);
        resultCard.classList.remove('d-none', 'border-danger');
        predictionText.textContent = prediction.message;
        confidenceText.textContent = `Estimated confidence: ${prediction.probability.toFixed(0)}%`;
        confidenceBar.style.width = `${prediction.probability.toFixed(0)}%`;
        confidenceBar.textContent = `${prediction.probability.toFixed(0)}%`;
        confidenceBar.className = `progress-bar ${prediction.isHighRisk ? 'bg-danger' : 'bg-success'}`;
        setLoading(false);
        showToast('Prediction complete', prediction.isHighRisk ? 'danger' : 'success');
    }, 1100);
});

form?.addEventListener('reset', () => {
    defaultState();
    showToast('Form reset', 'secondary');
});

defaultState();
