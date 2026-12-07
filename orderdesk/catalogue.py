"""Price list, stock and customer credit for Sharma Traders.

Wholesaler in Andheri West, Mumbai. Prices are the list prices the
agent quotes; the agent never invents a price. Names carry the Hindi
and Roman-Hindi forms customers actually type, plus the messy aliases
the matching step has to survive ("Maggi 12 wala box").
"""

CATALOGUE = [
    {
        "id": "maggi-12",
        "family": "maggi",
        "name_en": "Maggi Noodles 12-pack box",
        "name_hi": "Maggi 12 wala box",
        "aliases": ["maggi 12 pack", "maggi box", "maggi 12 wala box"],
        "unit": "box",
        "price": 480,
        "stock": 120,
    },
    {
        "id": "sugar-5kg",
        "family": "sugar",
        "name_en": "Sugar 5 kg bag",
        "name_hi": "Cheeni 5 kilo",
        "aliases": ["chini 5 kilo", "sugar 5kg", "cheeni 5 kilo bag"],
        "unit": "bag",
        "price": 230,
        "stock": 200,
    },
    {
        "id": "sugar-1kg",
        "family": "sugar",
        "name_en": "Sugar 1 kg pack",
        "name_hi": "Cheeni 1 kilo",
        "aliases": ["chini 1 kilo", "sugar 1kg", "cheeni 1 kilo pack"],
        "unit": "pack",
        "price": 48,
        "stock": 250,
    },
    {
        "id": "surf-1kg",
        "family": "surf",
        "name_en": "Surf Excel 1 kg pack",
        "name_hi": "Surf 1 kilo",
        "aliases": ["surf excel", "surf 1kg", "surf 1 kilo"],
        "unit": "pack",
        "price": 210,
        "stock": 60,
    },
    {
        "id": "atta-10kg",
        "family": "atta",
        "name_en": "Atta 10 kg bag",
        "name_hi": "Atta 10 kilo",
        "aliases": ["atta 10kg", "atta 10 kilo"],
        "unit": "bag",
        "price": 420,
        "stock": 80,
    },
    {
        "id": "rice-25kg",
        "family": "rice",
        "name_en": "Basmati Rice 25 kg bag",
        "name_hi": "Basmati chawal 25 kilo",
        "aliases": ["basmati 25kg", "rice 25kg", "chawal 25 kilo"],
        "unit": "bag",
        "price": 1450,
        "stock": 40,
    },
    {
        "id": "oil-5l",
        "family": "oil",
        "name_en": "Sunflower Oil 5 L jar",
        "name_hi": "Tel 5 litre",
        "aliases": ["sunflower oil 5l", "tel 5 litre", "oil 5 litre"],
        "unit": "jar",
        "price": 720,
        "stock": 35,
    },
    {
        "id": "tea-500g",
        "family": "tea",
        "name_en": "Tea Powder 500 g",
        "name_hi": "Chai patti 500 gram",
        "aliases": ["chai patti", "tea 500g", "chai 500 gram"],
        "unit": "pack",
        "price": 260,
        "stock": 90,
    },
    {
        "id": "salt-1kg",
        "family": "salt",
        "name_en": "Salt 1 kg pack",
        "name_hi": "Namak 1 kilo",
        "aliases": ["namak 1 kilo", "salt 1kg"],
        "unit": "pack",
        "price": 32,
        "stock": 300,
    },
    {
        "id": "biscuits",
        "family": "biscuits",
        "name_en": "Glucose Biscuits 24-pack carton",
        "name_hi": "Biscuit carton",
        "aliases": ["glucose biscuits", "biscuit carton", "biscuits carton"],
        "unit": "carton",
        "price": 340,
        "stock": 70,
    },
    {
        "id": "soap-100g",
        "family": "soap",
        "name_en": "Bathing Soap 100 g (pack of 6)",
        "name_hi": "Sabun 100 gram",
        "aliases": ["sabun 100g", "soap 100g", "nahane ka sabun"],
        "unit": "pack",
        "price": 185,
        "stock": 150,
    },
    {
        "id": "dal-5kg",
        "family": "dal",
        "name_en": "Toor Dal 5 kg bag",
        "name_hi": "Arhar dal 5 kilo",
        "aliases": ["toor dal 5kg", "arhar dal 5 kilo", "dal 5 kilo"],
        "unit": "bag",
        "price": 780,
        "stock": 45,
    },
    {
        "id": "namkeen-1kg",
        "family": "namkeen",
        "name_en": "Namkeen Mixture 1 kg pack",
        "name_hi": "Namkeen 1 kilo",
        "aliases": ["namkeen mixture", "namkeen 1 kilo"],
        "unit": "pack",
        "price": 190,
        "stock": 55,
    },
]

CUSTOMERS = {
    "ramesh-kirana": {
        "id": "ramesh-kirana",
        "name": "Ramesh Kirana Store",
        "phone": "+91 98200 11111",
        "credit_limit": 25000,
        "outstanding": 8200,
    },
    "anita-general": {
        "id": "anita-general",
        "name": "Anita General Store",
        "phone": "+91 98200 22222",
        "credit_limit": 15000,
        "outstanding": 14000,
    },
}

# Invoices already issued, for the UPI reconciliation case.
INVOICES = {
    "INV-1042": {
        "id": "INV-1042",
        "customer": "ramesh-kirana",
        "total": 1400,
        "description": "Maggi 12-pack x2, Sugar 5kg x1, Surf Excel 1kg x1",
    },
    "INV-1038": {
        "id": "INV-1038",
        "customer": "ramesh-kirana",
        "total": 2760,
        "description": "Atta 10kg x3, Toor Dal 5kg x2",
    },
}


def search_text(item):
    """All the text forms one catalogue item can be matched on."""
    return " | ".join(
        [item["name_en"], item["name_hi"]] + list(item["aliases"])
    )
