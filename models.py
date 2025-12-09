from sqlalchemy import (
    Column,
    ForeignKey,
    Integer,
    String,
    Date,
    Float,
    Text
)
from sqlalchemy.orm import declarative_base, relationship

Base = declarative_base()

class Должность(Base):
    __tablename__ = 'должность'
    __table_args__ = {'schema': 'УП'}
    id = Column(Integer, primary_key=True)
    наименование = Column(String(150), nullable=False)
    
    сотрудники = relationship("Сотрудники", back_populates="должность")

class Сотрудники(Base):
    __tablename__ = 'сотрудники'
    __table_args__ = {'schema': 'УП'}
    id = Column(Integer, primary_key=True, autoincrement=True)
    фамилия = Column(String(100), nullable=False)
    имя = Column(String(100), nullable=False)
    отчество = Column(String(100))
    id_должности = Column(Integer, ForeignKey('УП.должность.id'))
    дата_рождения = Column(Date, nullable=False)
    номер_паспорта = Column(String(6), nullable=False)
    серия_паспорта = Column(String(4), nullable=False)
    номер_карты = Column(String(16))
    
    должность = relationship("Должность", back_populates="сотрудники")
    заявки = relationship("Заявки", back_populates="сотрудник")

class Склады(Base):
    __tablename__ = 'склады'
    __table_args__ = {'schema': 'УП'}
    id = Column(Integer, primary_key=True, autoincrement=True)
    наименование = Column(String(150), nullable=False)
    адрес = Column(String(255))

    материалы = relationship("Материалы", back_populates="склад")

class ТипМатериала(Base):
    __tablename__ = 'тип_материала'
    __table_args__ = {'schema': 'УП'}
    id = Column(Integer, primary_key=True, autoincrement=True)
    название_типа = Column(String(100), nullable=False)
    процент_брака = Column(Float, nullable=False)
   
    материалы = relationship("Материалы", back_populates="тип_материала")

class Материалы(Base):
    __tablename__ = 'материалы'
    __table_args__ = {'schema': 'УП'}
    id = Column(Integer, primary_key=True, autoincrement=True)
    наименование = Column(String(200), nullable=False)
    цена = Column(Float, nullable=False)
    id_поставщика = Column(Integer, ForeignKey('УП.поставщики.id'))
    id_типа_материала = Column(Integer, ForeignKey('УП.тип_материала.id'))
    id_склада = Column(Integer, ForeignKey('УП.склады.id'), nullable=True)

    поставщик = relationship("Поставщики", back_populates="материалы")
    тип_материала = relationship("ТипМатериала", back_populates="материалы")
    склад = relationship("Склады", back_populates="материалы")
    материалы_продукции = relationship("МатериалыПродукции", back_populates="материал")

class Поставщики(Base):
    __tablename__ = 'поставщики'
    __table_args__ = {'schema': 'УП'}
    id = Column(Integer, primary_key=True, autoincrement=True)
    наименование = Column(String(200), nullable=False)
    ИНН = Column(String(10))

    материалы = relationship("Материалы", back_populates="поставщик")

class ТипПродукта(Base):
    __tablename__ = 'тип_продукта'
    __table_args__ = {'schema': 'УП'}
    id = Column(Integer, primary_key=True, autoincrement=True)
    название_типа = Column(String(100), nullable=False)
    коэффициент_типа = Column(Float, nullable=False)

    продукция = relationship("Продукция", back_populates="тип_продукта")

class Продукция(Base):
    __tablename__ = 'продукция'
    __table_args__ = {'schema': 'УП'}
    артикул = Column(String(50), primary_key=True)
    наименование = Column(String(200), nullable=False)
    описание = Column(Text)
    минимальная_цена = Column(Float)
    размер_упаковки = Column(String(50))
    вес_без_упаковки = Column(Float)
    вес_с_упаковкой = Column(Float)
    номер_стандарта = Column(String(50))
    время_производства = Column(Integer)
    себестоимость = Column(Float)
    номер_склада = Column(Integer)
    количество_людей_на_производстве = Column(Integer)
    id_типа_продукта = Column(Integer, ForeignKey('УП.тип_продукта.id'))
    
    тип_продукта = relationship("ТипПродукта", back_populates="продукция")
    материалы_продукции = relationship("МатериалыПродукции", back_populates="продукция")
    заявки = relationship("Заявки", back_populates="продукция")

class МатериалыПродукции(Base):
    __tablename__ = 'материалы_продукции'
    __table_args__ = {'schema': 'УП'}
    id = Column(Integer, primary_key=True, autoincrement=True)
    id_материала = Column(Integer, ForeignKey('УП.материалы.id'), nullable=False)
    артикул = Column(String(50), ForeignKey('УП.продукция.артикул'), nullable=False)
    количество = Column(Float, nullable=False)

    материал = relationship("Материалы", back_populates="материалы_продукции")
    продукция = relationship("Продукция", back_populates="материалы_продукции")

class Партнеры(Base):
    __tablename__ = 'партнеры'
    __table_args__ = {'schema': 'УП'}
    id = Column(Integer, primary_key=True, autoincrement=True)
    тип_партнера = Column(String(100), nullable=False)
    наименование = Column(String(200), nullable=False)
    адрес = Column(String(255), nullable=False)
    ИНН = Column(String(10), nullable=False)
    директор = Column(String(150), nullable=False)
    телефон = Column(String(20), nullable=False)
    email = Column(String(100), nullable=False)
    рейтинг = Column(Integer, nullable=False)

    заявки = relationship("Заявки", back_populates="партнер")

class Заявки(Base):
    __tablename__ = 'заявки'
    __table_args__ = {'schema': 'УП'}
    id = Column(Integer, primary_key=True, autoincrement=True)
    дата_продажи = Column(Date, nullable=False)
    id_партнера = Column(Integer, ForeignKey('УП.партнеры.id'), nullable=False)
    id_сотрудника = Column(Integer, ForeignKey('УП.сотрудники.id'), nullable=False)
    дата_производства = Column(Date, nullable=False)
    артикул_продукции = Column(String(50), ForeignKey('УП.продукция.артикул'), nullable=False)  # ВАЖНО: String, а не Integer
    цена = Column(Float, nullable=False)
    количество = Column(Float, nullable=False)
    сумма = Column(Float, nullable=False)
    время_производства = Column(String(50))

    сотрудник = relationship("Сотрудники", back_populates="заявки")
    продукция = relationship("Продукция", back_populates="заявки")
    партнер = relationship("Партнеры", back_populates="заявки")