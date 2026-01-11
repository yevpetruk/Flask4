from sqlalchemy import create_engine, select, func
from sqlalchemy.orm import sessionmaker, joinedload
from pathlib import Path

from models import Category, Product, Base
from schemas import *


class DBConnector:
    def __init__(self, engine):
        self.engine = engine
        self.Session = sessionmaker(bind=engine)

    def __enter__(self):
        self.session = self.Session()
        return self.session

    def __exit__(self, exc_type, exc_val, exc_tb):
        if exc_type:
            self.session.rollback()
        else:
            self.session.commit()
        self.session.close()


# Настройка БД
BASE_DIR = Path(__file__).parent
DB_PATH = BASE_DIR / 'test_database_hw.db'
engine = create_engine(f"sqlite:///{DB_PATH}", echo=True)
Base.metadata.create_all(bind=engine)

######

def create_category(session, raw_data):
    category = Category(**CategoryCreateSchema(**raw_data).model_dump())
    session.add(category)
    session.commit()
    return category


def create_product(session, raw_data):
    data = ProductCreateSchema(**raw_data)

    # Находим категорию
    category = session.scalars(
        select(Category).where(Category.name == data.category_name)
    ).first()

    if not category:
        raise ValueError(f"Категория '{data.category_name}' не найдена")

    # Создаем продукт
    product_data = data.model_dump()
    product_data['category_id'] = category.id
    product_data.pop('category_name')

    product = Product(**product_data)
    session.add(product)
    session.commit()
    return product


def get_all_categories_with_products(session):
    categories = session.scalars(
        select(Category).options(joinedload(Category.products))
    ).unique().all()

    result = []
    for category in categories:
        # Преобразуем продукты в схему
        products_info = []
        for product in category.products:
            products_info.append(ProductInfoSchema(
                name=product.name,
                price=product.price
            ))

        # Создаем схему категории
        category_schema = CategoryWithProductsSchema(
            name=category.name,
            description=category.description,
            products=products_info
        )
        result.append(category_schema)

    return result


def update_product_price(session, product_name, new_price):
    product = session.scalars(
        select(Product).where(Product.name == product_name)
    ).first()

    if not product:
        raise ValueError(f"Продукт '{product_name}' не найден")

    product.price = new_price
    session.commit()

    return ProductResponseSchema(
        name=product.name,
        price=product.price,
        in_stock=product.in_stock
    )


def get_product_count_by_category(session):
    return session.execute(
        select(Category.name, func.count(Product.id).label("product_count"))
        .join(Product, Category.id == Product.category_id, isouter=True)
        .group_by(Category.name)
    ).all()


def get_categories_with_multiple_products(session):
    return session.execute(
        select(Category.name, func.count(Product.id).label("product_count"))
        .join(Product, Category.id == Product.category_id, isouter=True)
        .group_by(Category.name)
        .having(func.count(Product.id) > 1)
    ).all()


#ВЫПОЛНЕНИЕ ЗАДАЧ

print("=" * 50)
print("ЗАДАЧА 1: Наполнение данными")
print("=" * 50)

# Проверяем, есть ли уже данные, чтобы не добавлять повторно
with DBConnector(engine) as session:
    existing_categories = session.scalars(select(Category)).all()
    if existing_categories:
        print("Данные уже существуют, пропускаем добавление...")
    else:
        # Добавление категорий
        print("\nДобавление категорий...")
        with DBConnector(engine) as session:
            for data in [
                {"name": "Электроника", "description": "Гаджеты и устройства."},
                {"name": "Книги", "description": "Печатные книги и электронные книги."},
                {"name": "Одежда", "description": "Одежда для мужчин и женщин."}
            ]:
                try:
                    cat = create_category(session, data)
                    print(f"✓ {cat.name}")
                except Exception as e:
                    print(f"✗ Ошибка: {e}")

        # Добавление продуктов
        print("\nДобавление продуктов...")
        with DBConnector(engine) as session:
            for data in [
                {"name": "Смартфон", "price": 299.99, "in_stock": True, "category_name": "Электроника"},
                {"name": "Ноутбук", "price": 499.99, "in_stock": True, "category_name": "Электроника"},
                {"name": "Научно-фантастический роман", "price": 15.99, "in_stock": True, "category_name": "Книги"},
                {"name": "Джинсы", "price": 40.50, "in_stock": True, "category_name": "Одежда"},
                {"name": "Футболка", "price": 20.00, "in_stock": True, "category_name": "Одежда"}
            ]:
                try:
                    prod = create_product(session, data)
                    print(f"✓ {prod.name}: {prod.price}")
                except Exception as e:
                    print(f"✗ Ошибка: {e}")

print("\n" + "=" * 50)
print("ЗАДАЧА 2: Чтение данных")
print("=" * 50)

with DBConnector(engine) as session:
    try:
        categories = get_all_categories_with_products(session)
        for cat in categories:
            print(f"\n{cat.name}: {cat.description}")
            for prod in cat.products:
                print(f"  - {prod.name}: {prod.price:.2f}")
    except Exception as e:
        print(f"Ошибка: {e}")

print("\n" + "=" * 50)
print("ЗАДАЧА 3: Обновление данных")
print("=" * 50)

with DBConnector(engine) as session:
    try:
        updated = update_product_price(session, "Смартфон", 349.99)
        print(f"Обновлено: {updated.name} → {updated.price}")
    except Exception as e:
        print(f"Ошибка: {e}")

print("\n" + "=" * 50)
print("ЗАДАЧА 4: Агрегация и группировка")
print("=" * 50)

with DBConnector(engine) as session:
    try:
        results = get_product_count_by_category(session)
        for name, count in results:
            print(f"{name}: {count} продукт(ов)")
    except Exception as e:
        print(f"Ошибка: {e}")

print("\n" + "=" * 50)
print("ЗАДАЧА 5: Группировка с фильтрацией")
print("=" * 50)

with DBConnector(engine) as session:
    try:
        results = get_categories_with_multiple_products(session)
        for name, count in results:
            print(f"{name}: {count} продукт(ов)")
    except Exception as e:
        print(f"Ошибка: {e}")

print("\n" + "=" * 50)
print("ВСЕ ЗАДАЧИ ВЫПОЛНЕНЫ")
print("=" * 50)