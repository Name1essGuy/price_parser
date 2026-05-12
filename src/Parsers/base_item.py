from abc import ABC
from typing import List


class Product(ABC):

    def __init__(self, manufacturer: str, model: str, memory: str | None, color: str, region: str | None, price: int):
        self.manufacturer = manufacturer
        self.model = model
        self.memory = memory
        self.color = color
        self.region = region
        self.price = price

    def get_item_info(self):
        return [self.manufacturer, self.model, self.memory, self.region, self.price]


class ProductCatalog(ABC):

    def __init__(self, supplier_name: str):
        self.supplier_name = supplier_name
        self.products: List[Product] = []

    def add_product(self, product: Product):
        self.products.append(product)

    def get_products(self):
        for product in self.products:
            item_data = product.get_item_info()
            print(item_data)
