function createShoppingList(plan) {
    const items = new Map();

    for (const element of plan.querySelectorAll('.print-only-plan .print-ingredient')) {
        const name = element.dataset.name.trim();
        const unit = element.dataset.unit.trim();
        const quantity = Number(element.dataset.quantity.replace(',', '.'));
        const key = name.toLowerCase() + '|' + unit.toLowerCase();

        if (!items.has(key)) {
            items.set(key, { name, unit, quantity: 0 });
        }
        if (Number.isFinite(quantity)) {
            items.get(key).quantity += quantity;
        }
    }

    const list = plan.querySelector('.shopping-items');
    list.replaceChildren();
    const sortedItems = [...items.values()].sort((a, b) => a.name.localeCompare(b.name));

    for (const item of sortedItems) {
        const element = document.createElement('li');
        const quantity = Number(item.quantity.toFixed(2));
        element.textContent = item.name + ' - ' + quantity + ' ' + item.unit;
        list.appendChild(element);
    }
}

function saveMealPlan(button) {
    const plan = button.closest('.meal-plan-column');
    createShoppingList(plan);

    const content = plan.querySelector('.print-only-plan');

    content.classList.remove('d-none');
    document.getElementById('pdfContent').value = content.innerText;
    content.classList.add('d-none');

    document.getElementById('pdfForm').submit();
}
document.querySelectorAll('.meal-plan-column').forEach(column => {
    const chart = column.querySelector('.energy-chart');
    if (!chart) return;

    const target = Number(chart.dataset.tdee.replace(',', '.'));
    const meals = [...column.querySelectorAll('.energy-entry')].map(entry => ({
        type: entry.dataset.meal.toLowerCase(),
        kcal: Number(entry.dataset.kcal.replace(',', '.'))
    }));
    const total = meals.reduce((sum, meal) => sum + meal.kcal, 0);
    const scale = target * 1.2;
    if (!(target > 0)) return;

    const colors = {
        breakfast: '#CFE2FF',
        lunch: '#9EC5FE',
        dinner: '#6EA8FE'
    };
    const bar = chart.querySelector('.progress');
    function segment(kcal, color, label) {
        if (kcal <= 0) return;
        const part = document.createElement('div');
        part.className = 'progress-bar';
        part.style.backgroundColor = color;
        part.style.width = (100 * kcal / scale) + '%';
        part.title = label + ': ' + Math.round(kcal) + ' kcal';
        bar.appendChild(part);
    }

    meals.forEach(meal => {
        segment(meal.kcal, colors[meal.type], meal.type);
    });

    const difference = Math.round(total - target);
    const gapLabel = chart.querySelector('.energy-gap-label');

    gapLabel.textContent = 'Difference from TDEE: ' + (difference > 0 ? '+' : '') + difference + ' kcal';
    gapLabel.classList.add('fw-bold');
        
});
