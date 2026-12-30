const token = document.querySelector('[name=csrfmiddlewaretoken]').value;
const result = document.querySelector('#result');

async function call(url, data) {
    const res = await fetch(url, {
        method: data ? 'POST' : 'GET',
        headers: {
            'Content-Type': 'application/json',
            'X-CSRFToken': token
        },
        body: data ? JSON.stringify(data) : undefined
    });

    const j = await res.json();

    if (!res.ok) throw Error(j.error || 'Request failed');

    return j;
}

function show(e) {
    result.textContent = e.message;
}

// Place Order and Automatic Tracking
document.querySelector('#order').addEventListener('submit', async e => {
    e.preventDefault();

    try {
        const items = [...document.querySelectorAll('[data-item]')]
            .filter(x => Number(x.value) > 0)
            .map(x => ({
                menu_item_id: Number(x.dataset.item),
                quantity: Number(x.value)
            }));

        const j = await call('/api/orders/', {
            table_id: Number(e.target.table_id.value),
            items
        });

        result.textContent = `Order #${j.id} placed. Total ₹${j.total}`;

        // Automatically open tracking page
        window.location.href = `/track/${j.id}/`;

    } catch (err) {
        show(err);
    }
});

// Table Reservation
const form = document.querySelector('#reserve');

document.querySelector('#check').onclick = async () => {
    try {
        if (!form.start.value || !form.end.value)
            throw Error('Select start and end first.');

        const q = new URLSearchParams({
            start: new Date(form.start.value).toISOString(),
            end: new Date(form.end.value).toISOString()
        });

        const j = await call('/api/tables/available/?' + q);

        form.table_id.replaceChildren();

        for (const t of j.tables) {
            const o = document.createElement('option');
            o.value = t.id;
            o.textContent = `Table ${t.number} (${t.capacity} seats)`;
            form.table_id.append(o);
        }

        result.textContent = `${j.tables.length} tables available.`;

    } catch (err) {
        show(err);
    }
};

form.addEventListener('submit', async e => {
    e.preventDefault();

    try {
        if (!form.table_id.value)
            throw Error('Check availability first.');

        const j = await call('/api/reservations/', {
            table_id: Number(form.table_id.value),
            guest: form.guest.value,
            guests: Number(form.guests.value),
            start: new Date(form.start.value).toISOString(),
            end: new Date(form.end.value).toISOString()
        });

        result.textContent = `Reservation #${j.id} confirmed.`;

    } catch (err) {
        show(err);
    }
});