"""Standard items a shop can copy into its own catalog.

An item's SKU is STD-<code>-<position>, so only append to a list: reordering or
removing a line would give old SKUs to different items.
Items carry no price or VAT rate. Each shop sets its own.
Item lines are "English | Bangla | unit". Branded items are in brand_data.py.
"""

from __future__ import annotations

from services.brand_data import branded_items

_RAW: list[tuple[str, str, str, str, str]] = [
    # (code, slug, name_en, name_bn, items)
    ("RIC", "rice-flour", "Rice & Flour", "চাল ও আটা", """
Miniket rice | মিনিকেট চাল | kg
Nazirshail rice | নাজিরশাইল চাল | kg
BR-28 rice | বিআর-২৮ চাল | kg
Swarna rice | স্বর্ণা চাল | kg
Chinigura aromatic rice | চিনিগুঁড়া চাল | kg
Kalijira rice | কালিজিরা চাল | kg
Basmati rice | বাসমতি চাল | kg
Flattened rice (chira) | চিড়া | kg
Puffed rice (muri) | মুড়ি | kg
Popped rice (khoi) | খই | kg
Atta (whole wheat flour) | আটা | kg
Maida (refined flour) | ময়দা | kg
Semolina (suji) | সুজি | kg
Rice flour | চালের গুঁড়া | kg
Gram flour (besan) | বেসন | kg
Cornflour | কর্নফ্লাওয়ার | pkt
Vermicelli (semai) | সেমাই | pkt
Sago | সাবুদানা | kg
"""),
    ("DAL", "pulses", "Pulses", "ডাল", """
Red lentil, local | দেশি মসুর ডাল | kg
Red lentil, imported | মোটা মসুর ডাল | kg
Mung dal | মুগ ডাল | kg
Chickpea | ছোলা | kg
Chickpea dal (boot) | বুটের ডাল | kg
Anchor dal | অ্যাংকর ডাল | kg
Black gram (mashkalai) | মাষকলাই ডাল | kg
Grass pea (khesari) | খেসারি ডাল | kg
Dried peas (dabli) | ডাবলি | kg
Soya chunks | সয়া বড়ি | pkt
"""),
    ("OIL", "oil-ghee", "Cooking Oil & Ghee", "ভোজ্য তেল ও ঘি", """
Soybean oil, loose | খোলা সয়াবিন তেল | ltr
Soybean oil 1 L | সয়াবিন তেল ১ লিটার | bottle
Soybean oil 2 L | সয়াবিন তেল ২ লিটার | bottle
Soybean oil 5 L | সয়াবিন তেল ৫ লিটার | bottle
Palm oil | পাম তেল | ltr
Mustard oil 500 ml | সরিষার তেল ৫০০ মিলি | bottle
Mustard oil 1 L | সরিষার তেল ১ লিটার | bottle
Sunflower oil 1 L | সূর্যমুখী তেল ১ লিটার | bottle
Olive oil 250 ml | অলিভ অয়েল ২৫০ মিলি | bottle
Ghee 200 g | ঘি ২০০ গ্রাম | pcs
Ghee 400 g | ঘি ৪০০ গ্রাম | pcs
Vanaspati (dalda) | ডালডা | kg
"""),
    ("SPC", "spices", "Spices", "মসলা", """
Turmeric powder | হলুদ গুঁড়া | pkt
Chili powder | মরিচ গুঁড়া | pkt
Coriander powder | ধনিয়া গুঁড়া | pkt
Cumin powder | জিরা গুঁড়া | pkt
Whole cumin | আস্ত জিরা | kg
Cardamom | এলাচ | kg
Cinnamon | দারুচিনি | kg
Cloves | লবঙ্গ | kg
Black pepper | গোলমরিচ | kg
Bay leaf | তেজপাতা | kg
Dried chili | শুকনা মরিচ | kg
Fenugreek | মেথি | kg
Panch phoron | পাঁচফোড়ন | pkt
Nigella seed | কালোজিরা | kg
Mustard seed | সরিষা | kg
Nutmeg | জায়ফল | pcs
Mace | জয়ত্রী | pkt
Garam masala | গরম মসলা | pkt
Biryani masala | বিরিয়ানি মসলা | pkt
Chicken masala | মুরগির মসলা | pkt
Meat curry masala | মাংসের মসলা | pkt
Fish curry masala | মাছের মসলা | pkt
Chotpoti masala | চটপটি মসলা | pkt
"""),
    ("SLT", "salt-sugar", "Salt, Sugar & Sweeteners", "লবণ, চিনি ও গুড়", """
Iodised salt 500 g | আয়োডিনযুক্ত লবণ ৫০০ গ্রাম | pkt
Iodised salt 1 kg | আয়োডিনযুক্ত লবণ ১ কেজি | pkt
Black salt | বিট লবণ | pkt
Sugar, white | সাদা চিনি | kg
Sugar, brown | লাল চিনি | kg
Date molasses | খেজুরের গুড় | kg
Cane molasses | আখের গুড় | kg
Candy sugar (misri) | মিছরি | kg
Honey 250 g | মধু ২৫০ গ্রাম | bottle
Honey 500 g | মধু ৫০০ গ্রাম | bottle
"""),
    ("DRY", "dairy-eggs", "Dairy & Eggs", "দুগ্ধজাত ও ডিম", """
Liquid milk 500 ml | তরল দুধ ৫০০ মিলি | pkt
Liquid milk 1 L | তরল দুধ ১ লিটার | pkt
Powdered milk 500 g | গুঁড়া দুধ ৫০০ গ্রাম | pkt
Powdered milk 1 kg | গুঁড়া দুধ ১ কেজি | pkt
Condensed milk | কনডেন্সড মিল্ক | pcs
Yogurt, sweet | মিষ্টি দই | pcs
Yogurt, plain | টক দই | pcs
Butter 100 g | মাখন ১০০ গ্রাম | pcs
Butter 200 g | মাখন ২০০ গ্রাম | pcs
Cheese | পনির | pcs
Chicken egg, farm | ফার্মের মুরগির ডিম | pcs
Chicken egg, local | দেশি মুরগির ডিম | pcs
Duck egg | হাঁসের ডিম | pcs
"""),
    ("BEV", "beverages", "Beverages", "পানীয়", """
Black tea 200 g | চা পাতা ২০০ গ্রাম | pkt
Black tea 400 g | চা পাতা ৪০০ গ্রাম | pkt
Tea bags | টি ব্যাগ | box
Green tea | গ্রিন টি | box
Instant coffee | ইনস্ট্যান্ট কফি | pcs
Drinking water 500 ml | খাবার পানি ৫০০ মিলি | bottle
Drinking water 1.5 L | খাবার পানি ১.৫ লিটার | bottle
Drinking water 5 L | খাবার পানি ৫ লিটার | bottle
Soft drink 250 ml | কোমল পানীয় ২৫০ মিলি | bottle
Soft drink 1 L | কোমল পানীয় ১ লিটার | bottle
Soft drink 2 L | কোমল পানীয় ২ লিটার | bottle
Fruit juice 250 ml | ফলের জুস ২৫০ মিলি | pcs
Fruit juice 1 L | ফলের জুস ১ লিটার | pcs
Energy drink | এনার্জি ড্রিংক | bottle
Powdered drink mix | শরবতের গুঁড়া | pkt
Chocolate malt drink | চকলেট মল্ট ড্রিংক | pcs
Rose syrup | রুহ আফজা জাতীয় শরবত | bottle
"""),
    ("SNK", "snacks", "Biscuits & Snacks", "বিস্কুট ও নাস্তা", """
Glucose biscuit | গ্লুকোজ বিস্কুট | pkt
Salted biscuit | সল্টেড বিস্কুট | pkt
Cream biscuit | ক্রিম বিস্কুট | pkt
Toast biscuit | টোস্ট বিস্কুট | pkt
Cookies | কুকিজ | pkt
Wafer | ওয়েফার | pkt
Potato chips | আলুর চিপস | pkt
Chanachur | চানাচুর | pkt
Roasted peanuts | ভাজা বাদাম | pkt
Chocolate bar | চকলেট বার | pcs
Candy | ক্যান্ডি | pkt
Lollipop | ললিপপ | pcs
Chewing gum | চুইংগাম | pcs
Cake, packaged | প্যাকেট কেক | pcs
"""),
    ("PKG", "packaged-food", "Noodles & Packaged Food", "নুডলস ও প্যাকেটজাত খাবার", """
Instant noodles, single | ইনস্ট্যান্ট নুডলস (একটি) | pkt
Instant noodles, family pack | ইনস্ট্যান্ট নুডলস (ফ্যামিলি প্যাক) | pkt
Cup noodles | কাপ নুডলস | pcs
Pasta | পাস্তা | pkt
Macaroni | ম্যাকারনি | pkt
Instant soup | ইনস্ট্যান্ট স্যুপ | pkt
Tomato ketchup | টমেটো কেচাপ | bottle
Chili sauce | চিলি সস | bottle
Soy sauce | সয়া সস | bottle
Vinegar | ভিনেগার | bottle
Mayonnaise | মেয়োনেজ | pcs
Mango pickle | আমের আচার | pcs
Mixed pickle | মিক্সড আচার | pcs
Fruit jam | জ্যাম | pcs
Fruit jelly | জেলি | pcs
Peanut butter | পিনাট বাটার | pcs
Cornflakes | কর্নফ্লেক্স | box
Oats | ওটস | pkt
Custard powder | কাস্টার্ড পাউডার | pkt
Baking powder | বেকিং পাউডার | pcs
Baking soda | খাবার সোডা | pkt
Yeast | ইস্ট | pkt
Raisins | কিশমিশ | kg
Dates | খেজুর | kg
Cashew nuts | কাজু বাদাম | kg
Almonds | কাঠ বাদাম | kg
Peanuts, raw | কাঁচা বাদাম | kg
"""),
    ("BKY", "bakery", "Bakery", "বেকারি", """
Bread loaf, small | পাউরুটি (ছোট) | pcs
Bread loaf, large | পাউরুটি (বড়) | pcs
Bun | বনরুটি | pcs
Rusk | রাস্ক | pkt
Plain cake | প্লেইন কেক | pcs
Patties | প্যাটিস | pcs
"""),
    ("FRZ", "frozen", "Frozen Food", "হিমায়িত খাবার", """
Frozen paratha | ফ্রোজেন পরোটা | pkt
Chicken nuggets | চিকেন নাগেট | pkt
Chicken sausage | চিকেন সসেজ | pkt
Singara, frozen | ফ্রোজেন সিঙ্গারা | pkt
Samosa, frozen | ফ্রোজেন সমুচা | pkt
French fries | ফ্রেঞ্চ ফ্রাই | pkt
Ice cream cup | আইসক্রিম কাপ | pcs
Ice cream 1 L | আইসক্রিম ১ লিটার | pcs
"""),
    ("VEG", "vegetables", "Vegetables", "শাকসবজি", """
Potato | আলু | kg
Onion, local | দেশি পেঁয়াজ | kg
Onion, imported | আমদানি পেঁয়াজ | kg
Garlic, local | দেশি রসুন | kg
Garlic, imported | আমদানি রসুন | kg
Ginger | আদা | kg
Green chili | কাঁচা মরিচ | kg
Tomato | টমেটো | kg
Eggplant | বেগুন | kg
Cauliflower | ফুলকপি | pcs
Cabbage | বাঁধাকপি | pcs
Pumpkin | মিষ্টি কুমড়া | kg
Bottle gourd | লাউ | pcs
Cucumber | শসা | kg
Carrot | গাজর | kg
Radish | মুলা | kg
Green bean | বরবটি | kg
Flat bean | শিম | kg
Okra | ঢেঁড়স | kg
Bitter gourd | করলা | kg
Pointed gourd | পটল | kg
Ridge gourd | ঝিঙা | kg
Taro root | কচুর মুখী | kg
Green papaya | কাঁচা পেঁপে | kg
Green banana | কাঁচা কলা | hali
Red amaranth | লাল শাক | bundle
Spinach | পালং শাক | bundle
Water spinach | কলমি শাক | bundle
Coriander leaves | ধনে পাতা | bundle
Lemon | লেবু | hali
"""),
    ("FRT", "fruits", "Fruits", "ফলমূল", """
Banana | পাকা কলা | hali
Mango | আম | kg
Jackfruit | কাঁঠাল | pcs
Litchi | লিচু | pcs
Guava | পেয়ারা | kg
Papaya, ripe | পাকা পেঁপে | kg
Pineapple | আনারস | pcs
Watermelon | তরমুজ | kg
Coconut | নারকেল | pcs
Green coconut | ডাব | pcs
Apple | আপেল | kg
Orange | কমলা | kg
Malta | মাল্টা | kg
Grapes | আঙুর | kg
Pomegranate | ডালিম | kg
Jujube (boroi) | বরই | kg
"""),
    ("MFS", "fish-meat", "Fish & Meat", "মাছ ও মাংস", """
Hilsa | ইলিশ মাছ | kg
Rohu | রুই মাছ | kg
Catla | কাতলা মাছ | kg
Pangas | পাঙ্গাস মাছ | kg
Tilapia | তেলাপিয়া মাছ | kg
Koi fish | কই মাছ | kg
Shrimp | চিংড়ি | kg
Small fish | ছোট মাছ | kg
Dried fish | শুঁটকি | kg
Broiler chicken | ব্রয়লার মুরগি | kg
Sonali chicken | সোনালি মুরগি | kg
Local chicken | দেশি মুরগি | kg
Duck | হাঁস | pcs
Beef | গরুর মাংস | kg
Mutton | খাসির মাংস | kg
"""),
    ("BBY", "baby-care", "Baby Care", "শিশু পরিচর্যা", """
Baby diaper, small | বেবি ডায়াপার (ছোট) | pkt
Baby diaper, medium | বেবি ডায়াপার (মাঝারি) | pkt
Baby diaper, large | বেবি ডায়াপার (বড়) | pkt
Baby wipes | বেবি ওয়াইপস | pkt
Baby cereal | বেবি সিরিয়াল | box
Baby lotion | বেবি লোশন | bottle
Baby oil | বেবি অয়েল | bottle
Baby soap | বেবি সাবান | pcs
Baby shampoo | বেবি শ্যাম্পু | bottle
Baby powder | বেবি পাউডার | pcs
Feeding bottle | ফিডিং বোতল | pcs
"""),
    ("PRS", "personal-care", "Personal Care", "ব্যক্তিগত পরিচর্যা", """
Bath soap | গোসলের সাবান | pcs
Handwash | হ্যান্ডওয়াশ | bottle
Shampoo sachet | শ্যাম্পু মিনি প্যাক | pcs
Shampoo bottle | শ্যাম্পু বোতল | bottle
Hair oil | চুলের তেল | bottle
Coconut oil | নারকেল তেল | bottle
Toothpaste | টুথপেস্ট | pcs
Toothbrush | টুথব্রাশ | pcs
Tooth powder | টুথ পাউডার | pcs
Face wash | ফেস ওয়াশ | pcs
Face cream | ফেস ক্রিম | pcs
Body lotion | বডি লোশন | bottle
Petroleum jelly | পেট্রোলিয়াম জেলি | pcs
Talcum powder | ট্যালকম পাউডার | pcs
Deodorant | ডিওডোরেন্ট | pcs
Perfume | পারফিউম | bottle
Razor | রেজর | pcs
Shaving cream | শেভিং ক্রিম | pcs
Sanitary napkin | স্যানিটারি ন্যাপকিন | pkt
Hair colour | চুলের রং | pcs
Comb | চিরুনি | pcs
Lipstick | লিপস্টিক | pcs
Nail polish | নেইল পলিশ | pcs
Henna (mehedi) | মেহেদি | pcs
"""),
    ("HOM", "household", "Cleaning & Household", "পরিষ্কার ও গৃহস্থালি", """
Detergent powder 500 g | ডিটারজেন্ট পাউডার ৫০০ গ্রাম | pkt
Detergent powder 1 kg | ডিটারজেন্ট পাউডার ১ কেজি | pkt
Laundry soap | কাপড় কাচার সাবান | pcs
Dishwashing bar | বাসন মাজার সাবান | pcs
Dishwashing liquid | ডিশওয়াশিং লিকুইড | bottle
Floor cleaner | ফ্লোর ক্লিনার | bottle
Toilet cleaner | টয়লেট ক্লিনার | bottle
Glass cleaner | গ্লাস ক্লিনার | bottle
Bleaching powder | ব্লিচিং পাউডার | pkt
Scrubber | স্ক্রাবার | pcs
Broom | ঝাড়ু | pcs
Mop | মপ | pcs
Toilet tissue | টয়লেট টিস্যু | pcs
Facial tissue | ফেসিয়াল টিস্যু | box
Paper napkin | পেপার ন্যাপকিন | pkt
Mosquito coil | মশার কয়েল | box
Mosquito spray | মশার স্প্রে | pcs
Air freshener | এয়ার ফ্রেশনার | pcs
Matchbox | দিয়াশলাই | box
Lighter | লাইটার | pcs
Candle | মোমবাতি | pkt
Incense stick | আগরবাতি | pkt
Garbage bag | ময়লার ব্যাগ | pkt
Shopping bag | বাজারের ব্যাগ | pcs
Aluminium foil | অ্যালুমিনিয়াম ফয়েল | pcs
"""),
    ("KIT", "kitchenware", "Kitchen & Plasticware", "রান্নাঘর ও প্লাস্টিক সামগ্রী", """
Plate | প্লেট | pcs
Glass | গ্লাস | pcs
Cup and saucer | কাপ-পিরিচ | pcs
Bowl | বাটি | pcs
Spoon | চামচ | dozen
Kitchen knife | রান্নার ছুরি | pcs
Cooking pot | হাঁড়ি | pcs
Frying pan | ফ্রাই প্যান | pcs
Pressure cooker | প্রেশার কুকার | pcs
Water jug | পানির জগ | pcs
Water bottle | পানির বোতল | pcs
Lunch box | টিফিন বক্স | pcs
Food container | খাবার রাখার বক্স | pcs
Plastic bucket | প্লাস্টিকের বালতি | pcs
Plastic mug | প্লাস্টিকের মগ | pcs
Plastic stool | প্লাস্টিকের টুল | pcs
One-time cup | ওয়ান টাইম কাপ | pkt
One-time plate | ওয়ান টাইম প্লেট | pkt
"""),
    ("STA", "stationery", "Stationery", "স্টেশনারি", """
Ball pen | বলপেন | pcs
Gel pen | জেল পেন | pcs
Pencil | পেন্সিল | pcs
Eraser | রাবার | pcs
Sharpener | শার্পনার | pcs
Ruler | স্কেল | pcs
Exercise book | খাতা | pcs
Notebook | নোটবুক | pcs
A4 paper ream | এ৪ কাগজ (রিম) | pkt
Coloured paper | রঙিন কাগজ | pcs
Colour pencil set | রং পেন্সিল সেট | box
Crayon set | ক্রেয়ন সেট | box
Marker | মার্কার | pcs
Highlighter | হাইলাইটার | pcs
Glue stick | গ্লু স্টিক | pcs
Adhesive tape | স্কচ টেপ | pcs
Stapler | স্ট্যাপলার | pcs
Staple pins | স্ট্যাপলার পিন | box
Paper clips | পেপার ক্লিপ | box
Scissors | কাঁচি | pcs
File folder | ফাইল ফোল্ডার | pcs
Envelope | খাম | pcs
Geometry box | জ্যামিতি বক্স | box
Calculator | ক্যালকুলেটর | pcs
School bag | স্কুল ব্যাগ | pcs
Marker, permanent | পার্মানেন্ট মার্কার | pcs
Whiteboard marker | হোয়াইটবোর্ড মার্কার | pcs
Fountain pen | ঝর্ণা কলম | pcs
Ink bottle | কালির বোতল | bottle
Pen refill | কলমের রিফিল | pcs
Mechanical pencil | মেকানিক্যাল পেন্সিল | pcs
Pencil lead | পেন্সিলের সিস | box
Correction pen | কারেকশন পেন | pcs
Pencil box | পেন্সিল বক্স | pcs
Clip board | ক্লিপ বোর্ড | pcs
Practical book | ব্যবহারিক খাতা | pcs
Drawing book | ড্রয়িং খাতা | pcs
Graph paper | গ্রাফ পেপার | pcs
Diary | ডায়েরি | pcs
Sticky notes | স্টিকি নোট | pcs
Register book | রেজিস্টার খাতা | pcs
Cash memo book | ক্যাশ মেমো বই | pcs
Voucher book | ভাউচার বই | pcs
Carbon paper | কার্বন পেপার | box
Legal paper ream | লিগ্যাল কাগজ (রিম) | pkt
Art paper | আর্ট পেপার | pcs
Binder clip | বাইন্ডার ক্লিপ | box
Board pin | বোর্ড পিন | box
Rubber band | রাবার ব্যান্ড | pkt
Punch machine | পাঞ্চ মেশিন | pcs
Anti-cutter | অ্যান্টি কাটার | pcs
Liquid glue | তরল আঠা | bottle
Water colour set | জলরং সেট | box
Poster colour set | পোস্টার কালার সেট | box
Paint brush, art | ছবি আঁকার তুলি | pcs
Whiteboard | হোয়াইটবোর্ড | pcs
Chalk | চক | box
Duster | ডাস্টার | pcs
ID card holder | আইডি কার্ড হোল্ডার | pcs
Gift wrapping paper | গিফট র‍্যাপিং পেপার | pcs
Greeting card | শুভেচ্ছা কার্ড | pcs
"""),
    ("ELC", "electrical", "Electrical", "বৈদ্যুতিক সামগ্রী", """
LED bulb 5 W | এলইডি বাল্ব ৫ ওয়াট | pcs
LED bulb 9 W | এলইডি বাল্ব ৯ ওয়াট | pcs
LED bulb 12 W | এলইডি বাল্ব ১২ ওয়াট | pcs
LED tube light | এলইডি টিউব লাইট | pcs
Bulb holder | বাল্ব হোল্ডার | pcs
Switch | সুইচ | pcs
Socket | সকেট | pcs
Plug | প্লাগ | pcs
Multiplug | মাল্টিপ্লাগ | pcs
Extension cord | এক্সটেনশন কর্ড | pcs
Electric wire | বৈদ্যুতিক তার | metre
Circuit breaker | সার্কিট ব্রেকার | pcs
AA battery | এএ ব্যাটারি | pcs
AAA battery | এএএ ব্যাটারি | pcs
Torch light | টর্চ লাইট | pcs
Ceiling fan | সিলিং ফ্যান | pcs
Table fan | টেবিল ফ্যান | pcs
Rechargeable fan | চার্জার ফ্যান | pcs
Electric kettle | ইলেকট্রিক কেটলি | pcs
Electric iron | ইস্ত্রি | pcs
Rice cooker | রাইস কুকার | pcs
Blender | ব্লেন্ডার | pcs
"""),
    ("MOB", "mobile-accessories", "Mobile & Accessories", "মোবাইল ও আনুষঙ্গিক", """
Phone charger | মোবাইল চার্জার | pcs
USB Type-C cable | টাইপ-সি ক্যাবল | pcs
Micro USB cable | মাইক্রো ইউএসবি ক্যাবল | pcs
Lightning cable | লাইটনিং ক্যাবল | pcs
Wired earphone | তারযুক্ত ইয়ারফোন | pcs
Wireless earbuds | ওয়্যারলেস ইয়ারবাড | pcs
Headphone | হেডফোন | pcs
Bluetooth speaker | ব্লুটুথ স্পিকার | pcs
Power bank | পাওয়ার ব্যাংক | pcs
Phone cover | মোবাইল কভার | pcs
Screen protector | স্ক্রিন প্রটেক্টর | pcs
Memory card | মেমোরি কার্ড | pcs
USB flash drive | পেনড্রাইভ | pcs
Feature phone | বাটন ফোন | pcs
Smartphone | স্মার্টফোন | pcs
Smart watch | স্মার্ট ওয়াচ | pcs
Computer mouse | কম্পিউটার মাউস | pcs
Keyboard | কিবোর্ড | pcs
"""),
    ("HRD", "hardware", "Hardware & Paint", "হার্ডওয়্যার ও রং", """
Nails | পেরেক | kg
Screws | স্ক্রু | pkt
Hinge | কব্জা | pcs
Door lock | দরজার লক | pcs
Padlock | তালা | pcs
Hammer | হাতুড়ি | pcs
Screwdriver | স্ক্রুড্রাইভার | pcs
Pliers | প্লায়ার্স | pcs
Measuring tape | মেজারিং টেপ | pcs
Saw | করাত | pcs
PVC pipe | পিভিসি পাইপ | ft
Pipe fitting | পাইপ ফিটিং | pcs
Water tap | পানির কল | pcs
Teflon tape | থ্রেড টেপ | pcs
Super glue | সুপার গ্লু | pcs
Sandpaper | শিরিষ কাগজ | pcs
Paint brush | রঙের ব্রাশ | pcs
Enamel paint 1 L | এনামেল পেইন্ট ১ লিটার | pcs
Wall paint 4 L | ওয়াল পেইন্ট ৪ লিটার | pcs
Cement | সিমেন্ট | bag
Rope | দড়ি | metre
"""),
    ("HLT", "health", "Health & First Aid", "স্বাস্থ্য ও প্রাথমিক চিকিৎসা", """
Oral saline (ORS) | ওরস্যালাইন | pkt
Adhesive bandage | ওয়ান টাইম ব্যান্ডেজ | pcs
Gauze bandage | গজ ব্যান্ডেজ | pcs
Cotton roll | তুলা | pcs
Antiseptic liquid | অ্যান্টিসেপটিক লিকুইড | bottle
Hand sanitizer | হ্যান্ড স্যানিটাইজার | bottle
Face mask | মাস্ক | box
Disposable gloves | ডিসপোজেবল গ্লাভস | box
Thermometer | থার্মোমিটার | pcs
Blood pressure monitor | ব্লাড প্রেশার মাপার যন্ত্র | pcs
Glucose powder | গ্লুকোজ পাউডার | pkt
Pain relief balm | ব্যথার বাম | pcs
"""),
    ("CLT", "clothing", "Clothing", "পোশাক", """
T-shirt | টি-শার্ট | pcs
Shirt | শার্ট | pcs
Pant | প্যান্ট | pcs
Panjabi | পাঞ্জাবি | pcs
Lungi | লুঙ্গি | pcs
Saree | শাড়ি | pcs
Salwar kameez set | সালোয়ার কামিজ সেট | set
Three-piece fabric | থ্রি-পিস কাপড় | set
Orna (scarf) | ওড়না | pcs
Hijab | হিজাব | pcs
Kids dress | শিশুদের পোশাক | pcs
Vest | গেঞ্জি | pcs
Underwear | অন্তর্বাস | pcs
Socks | মোজা | pair
Towel | তোয়ালে | pcs
Gamcha | গামছা | pcs
Bed sheet | বিছানার চাদর | pcs
Pillow cover | বালিশের কভার | pcs
Mosquito net | মশারি | pcs
Sweater | সোয়েটার | pcs
Blanket | কম্বল | pcs
Umbrella | ছাতা | pcs
Formal shirt | ফরমাল শার্ট | pcs
Casual shirt | ক্যাজুয়াল শার্ট | pcs
Polo shirt | পোলো শার্ট | pcs
Jeans pant | জিন্স প্যান্ট | pcs
Gabardine pant | গ্যাবার্ডিন প্যান্ট | pcs
Trouser | ট্রাউজার | pcs
Half pant | হাফ প্যান্ট | pcs
Jacket | জ্যাকেট | pcs
Hoodie | হুডি | pcs
Blazer | ব্লেজার | pcs
Pajama | পায়জামা | pcs
Fatua | ফতুয়া | pcs
Sherwani | শেরওয়ানি | pcs
Kurti | কুর্তি | pcs
Kameez | কামিজ | pcs
Salwar | সালোয়ার | pcs
Palazzo | পালাজো | pcs
Leggings | লেগিংস | pcs
Borka | বোরকা | pcs
Maxi (nightwear) | ম্যাক্সি | pcs
Petticoat | পেটিকোট | pcs
Blouse | ব্লাউজ | pcs
Brassiere | ব্রা | pcs
Shawl | শাল | pcs
Muffler | মাফলার | pcs
Baby frock | বেবি ফ্রক | pcs
Kids shirt-pant set | শিশুদের শার্ট-প্যান্ট সেট | set
Newborn dress set | নবজাতকের পোশাক সেট | set
School uniform set | স্কুল ইউনিফর্ম সেট | set
"""),
    ("FAB", "fabric-tailoring", "Fabric & Tailoring", "কাপড় ও দর্জি সামগ্রী", """
Cotton fabric | সুতি কাপড় | metre
Linen fabric | লিনেন কাপড় | metre
Silk fabric | সিল্ক কাপড় | metre
Georgette fabric | জর্জেট কাপড় | metre
Shirting fabric | শার্টের কাপড় | metre
Suiting fabric | প্যান্টের কাপড় | metre
Panjabi fabric | পাঞ্জাবির কাপড় | metre
Lining fabric | অস্তর কাপড় | metre
Unstitched three-piece | আনস্টিচ থ্রি-পিস | set
Sewing thread | সেলাইয়ের সুতা | pcs
Button | বোতাম | dozen
Zipper | চেইন (জিপার) | pcs
Elastic | ইলাস্টিক | metre
Lace | লেইস | metre
Sewing needle | সেলাইয়ের সুই | pkt
Measuring tape, tailor | দর্জির ফিতা | pcs
"""),
    ("ACC", "fashion-accessories", "Bags, Belts & Accessories", "ব্যাগ, বেল্ট ও অনুষঙ্গ", """
Belt | বেল্ট | pcs
Wallet | মানিব্যাগ | pcs
Handbag | হ্যান্ডব্যাগ | pcs
Backpack | ব্যাকপ্যাক | pcs
Travel bag | ট্রাভেল ব্যাগ | pcs
Cap | ক্যাপ | pcs
Tupi (prayer cap) | টুপি | pcs
Tie | টাই | pcs
Handkerchief | রুমাল | pcs
Sunglasses | সানগ্লাস | pcs
Wrist watch | হাতঘড়ি | pcs
Bangles | চুড়ি | set
Earrings, imitation | কানের দুল (ইমিটেশন) | pair
Necklace, imitation | গলার হার (ইমিটেশন) | pcs
Hair clip | চুলের ক্লিপ | pcs
Hair band | চুলের ব্যান্ড | pcs
"""),
    ("SHO", "footwear", "Footwear", "জুতা", """
Men's sandal | পুরুষদের স্যান্ডেল | pair
Women's sandal | মহিলাদের স্যান্ডেল | pair
Kids sandal | শিশুদের স্যান্ডেল | pair
Flip-flops | স্পঞ্জ স্যান্ডেল | pair
Leather shoes | চামড়ার জুতা | pair
Sports shoes | কেডস | pair
School shoes | স্কুল জুতা | pair
Shoe polish | জুতার কালি | pcs
"""),
    ("TOY", "toys-sports", "Toys & Sports", "খেলনা ও ক্রীড়া সামগ্রী", """
Toy car | খেলনা গাড়ি | pcs
Doll | পুতুল | pcs
Building blocks | বিল্ডিং ব্লক | box
Balloon | বেলুন | pkt
Ludo board | লুডু বোর্ড | pcs
Chess set | দাবা সেট | set
Carrom board | ক্যারম বোর্ড | pcs
Playing cards | তাস | pkt
Cricket bat | ক্রিকেট ব্যাট | pcs
Tennis ball | টেনিস বল | pcs
Football | ফুটবল | pcs
Badminton racket | ব্যাডমিন্টন র‍্যাকেট | pair
Shuttlecock | শাটলকক | box
Skipping rope | স্কিপিং রোপ | pcs
"""),
]

_EXPENSES = """
Shop rent | দোকান ভাড়া
Electricity bill | বিদ্যুৎ বিল
Gas bill | গ্যাস বিল
Water bill | পানির বিল
Internet & phone | ইন্টারনেট ও ফোন
Staff salary | কর্মচারীর বেতন
Staff meals & tea | নাস্তা ও চা
Transport & delivery | পরিবহন ও ডেলিভারি
Loading & labour | লোডিং ও মজুরি
Packaging | প্যাকেজিং
Repair & maintenance | মেরামত ও রক্ষণাবেক্ষণ
Cleaning | পরিচ্ছন্নতা
Stationery & printing | স্টেশনারি ও প্রিন্টিং
Marketing & advertising | প্রচার ও বিজ্ঞাপন
Licence & fees | লাইসেন্স ও ফি
Bank & mobile banking charges | ব্যাংক ও মোবাইল ব্যাংকিং চার্জ
Security | নিরাপত্তা
Donation | দান
Miscellaneous | বিবিধ
"""


def _fields(block: str) -> list[list[str]]:
    return [[part.strip() for part in line.split("|")] for line in block.strip().splitlines()]


CATEGORIES: list[dict] = [
    {
        "slug": slug,
        "name_en": name_en,
        "name_bn": name_bn,
        "items": [
            {
                "sku": f"STD-{code}-{n:03d}", "name_en": en, "name_bn": bn, "unit": unit,
                "brand": None, "manufacturer": None,
            }
            for n, (en, bn, unit) in enumerate(_fields(block), start=1)
        ]
        + branded_items(code, slug),
    }
    for code, slug, name_en, name_bn, block in _RAW
]

EXPENSE_CATEGORIES: list[dict] = [{"name_en": en, "name_bn": bn} for en, bn in _fields(_EXPENSES)]
