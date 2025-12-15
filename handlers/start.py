from aiogram import Router, F
from aiogram.filters import CommandStart
from aiogram.types import Message, CallbackQuery
from aiogram.fsm.context import FSMContext
from keyboards.keyboards import asosiy_menyu, login_menyu
from states import LoginState, SignupStates, OrderStates
from aiogram.types import InlineKeyboardMarkup, InlineKeyboardButton

from services.api import post, get, API_URL

router = Router()


@router.message(CommandStart())
async def handler_start(message: Message):
    await message.answer("salom bu bot orqali taomlar buyurtma qilishingiz mumkin", reply_markup=asosiy_menyu)


@router.message(F.text == "Royxatdan otish")
async def signup_handler(message: Message, state: FSMContext):
    await message.answer("username kiriting:")
    await state.set_state(SignupStates.username)


@router.message(SignupStates.username)
async def signup_username(message: Message, state: FSMContext):
    await state.update_data(username=message.text)
    await message.answer("parol kiriting:")
    await state.set_state(SignupStates.password)


@router.message(SignupStates.password)
async def signup_password(message: Message, state: FSMContext):
    await state.update_data(password=message.text)
    await message.answer("telefon raqam kiriting:\nmasalan: +998901234567")
    await state.set_state(SignupStates.phone)


@router.message(SignupStates.phone)
async def signup_phone(message: Message, state: FSMContext):
    data = await state.get_data()

    status, response = await post(
        f"{API_URL}/signup/",
        {
            "username": data["username"],
            "password": data["password"],
            "phone": message.text
        }
    )
    
    if status is None:
        await message.answer(f"xatolik: {response.get('error')}")
        await state.clear()
        return

    if status in (200, 201):
        await message.answer("siz muvaffaqiyatli royxatdan o'tdingiz\n\nendi 'login qilish' tugmasini bosing", reply_markup=asosiy_menyu)
    else:
        error_detail = response.get('detail') or response.get('error') or response
        await message.answer(f"ro'yxatdan otishda xatolik:\n")

    await state.clear()


@router.message(F.text == "Login qilish")
async def login_start(message: Message, state: FSMContext):
    await message.answer("username kiriting:")
    await state.set_state(LoginState.username)


@router.message(LoginState.username)
async def login_username(message: Message, state: FSMContext):
    await state.update_data(username=message.text)
    await message.answer("parol kiriting:")
    await state.set_state(LoginState.password)


@router.message(LoginState.password)
async def login_password(message: Message, state: FSMContext):
    data = await state.get_data()
    
    status, response = await post(
        f"{API_URL}/login/",
        {
            "username": data["username"],
            "password": message.text
        }
    )
    
    if status is None:
        await message.answer("Server bilan boglanishda hatolik")
        await state.clear()
        return
        
    if status in (200, 201):
        token = response.get("access")
        if token:
            await state.update_data(token=token, username=data["username"])
            await state.set_state(None)
            
            await message.answer(f"login qilindi {data['username']}", reply_markup=login_menyu)
        else:
            await message.answer("token olinmadi")
            await state.clear()
    else:
        error_msg = response.get("detail")  or "username yoki parol noto'g'ri"
        await message.answer(f"login xatolik qaytadan urinib ko'ring yoki avval ro'yxatdan o'ting")
        await state.clear()


@router.message(F.text == "Mahsulotlarni korish")
async def get_foods(message: Message, state: FSMContext):
    data = await state.get_data()
    token = data.get("token")

    if not token:
        await message.answer(f"avval login qiling", reply_markup=asosiy_menyu)
        return

    await message.answer(f"mahsulotlar...\n MAHSULOTLARDAN 2 TANLASH UCHUN QAYTA OSH MAHSULOTNI BOSING")


    status, response = await get(f"{API_URL}/foods/", token=token)
    
    if status is None:
        await message.answer("server bilan bog'lanishda xatolik")
        return
    
    if status not in (200, 201):
        if status == 401:
            await message.answer(f"qaytadan login qiling", reply_markup=asosiy_menyu)
            await state.clear()
        else:
            await message.answer(f"mahsulotlar yuklanmadi")
        return

    results = response.get("results", [])
   

    if not results:
        await message.answer("hozircha mahsulotlar mavjud emas")
        return

    await message.answer(f"jami {len(results)} ta mahsulot topildi:")
    
    for item in results:
        kb = InlineKeyboardMarkup(inline_keyboard=[
            [InlineKeyboardButton(text="buyurtmaga qo'shish", callback_data=f"add_{item['id']}")]
        ])
        mavjud = "mavjud" if item.get('mavjud') else "mavjud emas"
        await message.answer(
            f"{item['nomi']}\n"
            f"narxi: {item['narxi']} som\n"
            f"turi: {item['turi']}\n"
            f"{mavjud}",
            reply_markup=kb
        )


@router.callback_query(lambda c: c.data.startswith("add_"))
async def add_to_order(callback: CallbackQuery, state: FSMContext):
    food_id = int(callback.data.split("_")[1])
    order_data = await state.get_data()
    items = order_data.get("buyurtma", [])

    for i in items:
        if i["food_id"] == food_id:
            i["count"] += 1
            await callback.answer(f"soni: {i['count']}")
            break
    else:
        items.append({"food_id": food_id, "count": 1})
        await callback.answer("mahsulot buyurtmaga qo'shildi")

    await state.update_data(buyurtma=items)


@router.message(F.text == "Buyurtmalar tarixi")
async def order_history(message: Message, state: FSMContext):
    data = await state.get_data()
    token = data.get("token")

    if not token:
        await message.answer("avval login qiling", reply_markup=asosiy_menyu)
        return

    await message.answer("buyurtmalar tarixi...")

    status, response = await get(f"{API_URL}/buyurtma/tarix/", token=token)
    
    if status is None:
        await message.answer(f"server bilan boglanishda xatolik")
        return
    
    if status not in (200, 201):
        if status == 401:
            await message.answer("qaytadan login qiling", reply_markup=asosiy_menyu)
            await state.clear()
        else:
            await message.answer(f"buyurtmalarni olishda xatolik)")
        return

    orders = response if isinstance(response, list) else response.get('results', [])
    
    if not orders:
        await message.answer("sizda hali buyurtmalar yo'q")
        return

    await message.answer(f"sizning buyurtmalaringiz ({len(orders)} ta):")
    
    for order in orders:
        order_id = order.get('id', 'n/a')
        manzil = order.get('manzil', 'ko\'rsatilmagan')
        total_price = order.get('total_price', 0)
        status_text = order.get('status', 'noma\'lum')
        created_at = order.get('created_at', '')
        
        sana = created_at[:10] if created_at else 'n/a'
        vaqt = created_at[11:16] if len(created_at) > 16 else ''
        
        order_text = (
            f"buyurtma #{order_id}\n"
            f"status: {status_text.title()}\n"
            f"manzil: {manzil}\n"
            f"jami: {total_price} som\n"
            f"sana: {sana} {vaqt}\n"
        )
        
        await message.answer(order_text)


@router.message(F.text == "Buyurtmani yuborish")
async def submit_order(message: Message, state: FSMContext):
    data = await state.get_data()
    items = data.get("buyurtma", [])
    token = data.get("token")

    if not token:
        await message.answer("avval login qiling!", reply_markup=asosiy_menyu)
        return

    if not items:
        await message.answer("buyurtma bo'sh\n\navval mahsulotlarni ko'rib, buyurtmaga qo'shing")
        return

    summary = "buyurtma tarkibi:\n\n"
    for item in items:
        summary += f"mahsulot id: {item['food_id']} - {item['count']} dona\n"
    summary += "\npromokod bormi? (bo'lmasa 'yoq' yoki 'otkazish' deb yozing):"
    
    await message.answer(summary)
    await state.set_state(OrderStates.promokod)


@router.message(OrderStates.promokod)
async def order_promokod(message: Message, state: FSMContext):
    promokod_text = message.text.strip().lower()
    
    if promokod_text in ['yoq', "yo'q", 'otkazish', 'yok', 'yoq',"o'tkazish"]:
        promokod = ""
    else:
        promokod = message.text.strip()
    
    await state.update_data(promokod=promokod)
    await message.answer("manzilni kiriting:")
    await state.set_state(OrderStates.manzil)


@router.message(OrderStates.manzil)
async def order_manzil(message: Message, state: FSMContext):
    manzil = message.text
    data = await state.get_data()
    items = data.get("buyurtma", [])
    token = data.get("token")
    promokod = data.get("promokod", "")

    if not token:
        await message.answer("qaytadan login qiling", reply_markup=asosiy_menyu)
        await state.clear()
        return

    if not items:
        await message.answer("buyurtma bo'sh")
        await state.clear()
        return

    payload = {
        "manzil": manzil,
        "buyurtma": items,
        "promokod": promokod
    }

    await message.answer(f"buyurtma yuborilmoqda...\n\nmahsulotlar soni: {len(items)}")

    status, response = await post(f"{API_URL}/buyurtma/", payload, token=token)
    
    if status is None:
        await message.answer(f"server bilan bog'lanishda xatolik")
        await state.clear()
        return
    
    if status in (200, 201):
        total = response.get('total_price', 0)
        await message.answer(
            f"buyurtma qabul qilindi\n\n"
            f"jami summa: {total} som\n"
            f"manzil: {manzil}\n\n"
            f"tez orada yetkazib beramiz",
            reply_markup=login_menyu
        )
        await state.update_data(buyurtma=[])
        await state.set_state(None)
    else:
        error_msg = response.get('error') or response.get('detail') or response
        await message.answer(
            f"buyurtmani yuborishda xatolik\n\n"
            f"status kod: {status}\n"
            f"xatolik: {error_msg}\n\n"
            f"payload: {payload}"
        )
        await state.clear()