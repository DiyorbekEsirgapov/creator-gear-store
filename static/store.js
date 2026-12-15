const cartKey = 'creator-gear-store.cart';
const priceFormat = new Intl.NumberFormat('en-US');

export function formatPrice(amount) {
    return `${priceFormat.format(amount)} UZS`;
}

export async function fetchProducts(url) {
    const response = await fetch(url);
    if (!response.ok) {
        throw new Error(`Products request failed (${response.status})`);
    }
    return response.json();
}

export function readCart() {
    const saved = localStorage.getItem(cartKey);
    let entries;
    try {
        entries = JSON.parse(saved);
    } catch {
        return new Map();
    }

    if (!entries || typeof entries !== 'object' || Array.isArray(entries)) {
        return new Map();
    }

    return new Map(Object.entries(entries)
        .map(([id, quantity]) => [Number(id), quantity])
        .filter(([id, quantity]) => Number.isSafeInteger(id) && id > 0 &&
            Number.isSafeInteger(quantity) && quantity > 0));
}

export function setCartQuantity(id, quantity) {
    const cart = readCart();
    if (quantity === 0) {
        cart.delete(id);
    } else {
        cart.set(id, quantity);
    }
    localStorage.setItem(cartKey, JSON.stringify(Object.fromEntries(cart)));
    return cart;
}

export function removeOrderedItems(ordered) {
    const cart = readCart();
    for (const [id, quantity] of ordered) {
        const remaining = (cart.get(id) ?? 0) - quantity;
        if (remaining > 0) {
            cart.set(id, remaining);
        } else {
            cart.delete(id);
        }
    }
    localStorage.setItem(cartKey, JSON.stringify(Object.fromEntries(cart)));
}
