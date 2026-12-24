"""Manufacturers, their brands, and branded items for the standard catalog.

Checked on 2026-12-24 against company sites, news reports and online shop listings. An item is
here only if a shop listed that name and size. No price, VAT rate or factory barcode is given:
each shop sets the first two, and a guessed barcode would sell the wrong item.

A branded item's SKU is STD-<category code>-B<position>, so only append to a list: reordering or
removing a line would give old SKUs to different items.
"""

from __future__ import annotations

# "Manufacturer | brand, brand, ..."
_BRANDS = """
Square Food & Beverage | Radhuni, Ruchi, Chashi, Chopstick, Aaram
Square Toiletries | Meril, Jui, Senora, Chaka, Magic, Kool, Sepnil, Supermom, WhitePlus
Unilever Bangladesh | Lux, Lifebuoy, Dove, Sunsilk, Clear, Glow & Lovely, Pond's, Vaseline, Pepsodent, Closeup, Wheel, Rin, Surf Excel, Vim, Horlicks, Maltova, Boost, Knorr
Reckitt | Dettol, Harpic, Lizol, Mortein, Veet, Durex, Trix, Airwick
ACI | ACI Pure, Savlon, ACI Aerosol, Freedom, Sparkle
Marico Bangladesh | Parachute, Nihar, Saffola, Just for Baby, Set Wet, Livon
Kohinoor Chemical | Tibet, Sandalina, Bactrol, Fast Wash, Ice Cool, Clean Master
PRAN-RFL Group | PRAN, Frooto, Mr. Noodles, Potata, All Time, Bisk Club, RFL, Click
Meghna Group of Industries | Fresh, No.1, Actifit, Super Fresh
City Group | Teer, Sun, Natural, Bengal, Jibon, Quick Bite
Bangladesh Edible Oil | Rupchanda, Fortune, King's, Meizan, Veola
T.K. Group | Pusti
Bashundhara Group | Bashundhara, Diapant
Olympic Industries | Olympic, Foodie
Haque Food Industries | Haque
Danish Foods | Danish
Bombay Sweets | Bombay Sweets
Cocola Food Products | Cocola
Akij Food & Beverage | Mojo, Speed, Clemon, Frutika, Spa, Farm Fresh, Cheeky Monkey
Coca-Cola | Coca-Cola, Sprite, Fanta, Kinley
PepsiCo | Pepsi, 7Up, Mirinda, Mountain Dew, Aquafina
Globe Soft Drinks | Royal Tiger
Partex Beverage | Mum, RC Cola
Nestlé Bangladesh | Maggi, Nescafé, Nido, Cerelac, Lactogen, Munch, Milo
Perfetti Van Melle | Alpenliebe, Mentos, Center Fresh, Center Fruit, Juzt Jelly
Mondelez | Cadbury
Arla Foods | Dano
Abul Khair Group | Marks, Starship, AMA, Seylon
New Zealand Dairy | Diploma
BRAC Dairy | Aarong Dairy
Bangladesh Milk Producers' Cooperative Union | Milk Vita
Abdul Monem | Igloo
Dhaka Ice Cream Industries | Polar
Sanowara Group | Kwality
Ispahani | Mirzapore, Blender's Choice, Zareen
Kazi & Kazi Tea Estate | Kazi & Kazi
Kazi Farms Group | Kazi Farms Kitchen
Golden Harvest | Golden Harvest
SMC Enterprise | ORSaline-N, Joya, Smile, SMC Plus
Incepta | NeoCare
Haleon | Sensodyne
Procter & Gamble | Gillette
Matador Group | Matador
GQ Ball Pen Industries | Econo
Faber-Castell | Faber-Castell
Quasem Industries | Sunlite
Super Star Group | Super Star
Bangladesh Lamps | Transtec
Walton | Walton
Signify | Philips
"""

# Category slug -> "Brand | English | Bangla | unit"
_ITEMS: dict[str, str] = {
    "rice-flour": """
Chashi | Chashi Aromatic Chinigura Rice 1 kg | চাষী চিনিগুঁড়া চাল ১ কেজি | pkt
PRAN | PRAN Chinigura Aromatic Rice 1 kg | প্রাণ চিনিগুঁড়া চাল ১ কেজি | pkt
Fresh | Fresh Chinigura Rice 1 kg | ফ্রেশ চিনিগুঁড়া চাল ১ কেজি | pkt
Teer | Teer Chinigura Rice 1 kg | তীর চিনিগুঁড়া চাল ১ কেজি | pkt
Teer | Teer Atta 2 kg | তীর আটা ২ কেজি | pkt
Teer | Teer Whole Wheat Atta 2 kg | তীর হোল হুইট আটা ২ কেজি | pkt
Teer | Teer Maida 2 kg | তীর ময়দা ২ কেজি | pkt
Teer | Teer Suji 500 g | তীর সুজি ৫০০ গ্রাম | pkt
Fresh | Fresh Atta 2 kg | ফ্রেশ আটা ২ কেজি | pkt
Fresh | Fresh Maida 2 kg | ফ্রেশ ময়দা ২ কেজি | pkt
Fresh | Fresh Suji 500 g | ফ্রেশ সুজি ৫০০ গ্রাম | pkt
ACI Pure | ACI Pure Atta 2 kg | এসিআই পিওর আটা ২ কেজি | pkt
ACI Pure | ACI Pure Maida 2 kg | এসিআই পিওর ময়দা ২ কেজি | pkt
ACI Pure | ACI Pure Suji 500 g | এসিআই পিওর সুজি ৫০০ গ্রাম | pkt
Bashundhara | Bashundhara Atta 2 kg | বসুন্ধরা আটা ২ কেজি | pkt
Bashundhara | Bashundhara Suji 500 g | বসুন্ধরা সুজি ৫০০ গ্রাম | pkt
PRAN | PRAN Vermicelli Semai 200 g | প্রাণ সেমাই ২০০ গ্রাম | pkt
PRAN | PRAN Puffed Rice (Muri) 250 g | প্রাণ মুড়ি ২৫০ গ্রাম | pkt
""",
    "oil-ghee": """
Rupchanda | Rupchanda Soybean Oil 1 L | রূপচাঁদা সয়াবিন তেল ১ লিটার | bottle
Rupchanda | Rupchanda Soybean Oil Poly 1 L | রূপচাঁদা সয়াবিন তেল পলি ১ লিটার | pkt
Rupchanda | Rupchanda Soybean Oil 2 L | রূপচাঁদা সয়াবিন তেল ২ লিটার | bottle
Rupchanda | Rupchanda Soybean Oil 5 L | রূপচাঁদা সয়াবিন তেল ৫ লিটার | bottle
Teer | Teer Soybean Oil 5 L | তীর সয়াবিন তেল ৫ লিটার | bottle
Fresh | Fresh Soybean Oil 2 L | ফ্রেশ সয়াবিন তেল ২ লিটার | bottle
Fresh | Fresh Soybean Oil 5 L | ফ্রেশ সয়াবিন তেল ৫ লিটার | bottle
Bashundhara | Bashundhara Soybean Oil 5 L | বসুন্ধরা সয়াবিন তেল ৫ লিটার | bottle
Pusti | Pusti Soybean Oil Poly 1 L | পুষ্টি সয়াবিন তেল পলি ১ লিটার | pkt
Pusti | Pusti Soybean Oil 2 L | পুষ্টি সয়াবিন তেল ২ লিটার | bottle
Pusti | Pusti Soybean Oil 3 L | পুষ্টি সয়াবিন তেল ৩ লিটার | bottle
Radhuni | Radhuni Mustard Oil 80 ml | রাঁধুনী সরিষার তেল ৮০ মিলি | bottle
Radhuni | Radhuni Mustard Oil 250 ml | রাঁধুনী সরিষার তেল ২৫০ মিলি | bottle
Radhuni | Radhuni Mustard Oil 500 ml | রাঁধুনী সরিষার তেল ৫০০ মিলি | bottle
Radhuni | Radhuni Mustard Oil 1 L | রাঁধুনী সরিষার তেল ১ লিটার | bottle
Teer | Teer Mustard Oil 250 ml | তীর সরিষার তেল ২৫০ মিলি | bottle
Fresh | Fresh Mustard Oil 500 ml | ফ্রেশ সরিষার তেল ৫০০ মিলি | bottle
Fresh | Fresh Mustard Oil 1 L | ফ্রেশ সরিষার তেল ১ লিটার | bottle
Aarong Dairy | Aarong Dairy Pure Ghee 200 g | আড়ং ডেইরি খাঁটি ঘি ২০০ গ্রাম | pcs
Farm Fresh | Farm Fresh Ghee 1 kg | ফার্ম ফ্রেশ ঘি ১ কেজি | pcs
Milk Vita | Milk Vita Ghee 400 g | মিল্ক ভিটা ঘি ৪০০ গ্রাম | pcs
""",
    "spices": """
Radhuni | Radhuni Turmeric Powder 200 g | রাঁধুনী হলুদ গুঁড়া ২০০ গ্রাম | pkt
Radhuni | Radhuni Turmeric Powder 500 g | রাঁধুনী হলুদ গুঁড়া ৫০০ গ্রাম | pkt
Radhuni | Radhuni Chili Powder 200 g | রাঁধুনী মরিচ গুঁড়া ২০০ গ্রাম | pkt
Radhuni | Radhuni Chili Powder 500 g | রাঁধুনী মরিচ গুঁড়া ৫০০ গ্রাম | pkt
Radhuni | Radhuni Coriander Powder 200 g | রাঁধুনী ধনিয়া গুঁড়া ২০০ গ্রাম | pkt
Radhuni | Radhuni Coriander Powder 500 g | রাঁধুনী ধনিয়া গুঁড়া ৫০০ গ্রাম | pkt
Radhuni | Radhuni Cumin Powder 100 g | রাঁধুনী জিরা গুঁড়া ১০০ গ্রাম | pkt
Radhuni | Radhuni Cumin Powder 200 g | রাঁধুনী জিরা গুঁড়া ২০০ গ্রাম | pkt
Radhuni | Radhuni Garam Masala 15 g | রাঁধুনী গরম মসলা ১৫ গ্রাম | pkt
Radhuni | Radhuni Biryani Masala 40 g | রাঁধুনী বিরিয়ানি মসলা ৪০ গ্রাম | pkt
Radhuni | Radhuni Chicken Masala 20 g | রাঁধুনী মুরগির মসলা ২০ গ্রাম | pkt
Radhuni | Radhuni Chicken Masala 100 g | রাঁধুনী মুরগির মসলা ১০০ গ্রাম | pkt
Radhuni | Radhuni Meat Curry Masala 100 g | রাঁধুনী মাংসের মসলা ১০০ গ্রাম | pkt
Radhuni | Radhuni Kabab Masala 50 g | রাঁধুনী কাবাব মসলা ৫০ গ্রাম | pkt
""",
    "salt-sugar": """
ACI Pure | ACI Pure Salt 1 kg | এসিআই পিওর লবণ ১ কেজি | pkt
Fresh | Fresh Super Premium Salt 1 kg | ফ্রেশ সুপার প্রিমিয়াম লবণ ১ কেজি | pkt
Fresh | Fresh Refined Sugar 1 kg | ফ্রেশ চিনি ১ কেজি | pkt
Teer | Teer Sugar 1 kg | তীর চিনি ১ কেজি | pkt
""",
    "dairy-eggs": """
Dano | Dano Daily Pushti Milk Powder 500 g | ডানো ডেইলি পুষ্টি গুঁড়া দুধ ৫০০ গ্রাম | pkt
Dano | Dano Daily Pushti Milk Powder 1 kg | ডানো ডেইলি পুষ্টি গুঁড়া দুধ ১ কেজি | pkt
Dano | Dano Power Full Cream Milk Powder 500 g | ডানো পাওয়ার গুঁড়া দুধ ৫০০ গ্রাম | pkt
Dano | Dano Power Full Cream Milk Powder 1 kg | ডানো পাওয়ার গুঁড়া দুধ ১ কেজি | box
Diploma | Diploma Full Cream Milk Powder 500 g | ডিপ্লোমা গুঁড়া দুধ ৫০০ গ্রাম | pkt
Diploma | Diploma Full Cream Milk Powder 1 kg | ডিপ্লোমা গুঁড়া দুধ ১ কেজি | pkt
Marks | Marks Full Cream Milk Powder 500 g | মার্কস গুঁড়া দুধ ৫০০ গ্রাম | pkt
Marks | Marks Full Cream Milk Powder 1 kg | মার্কস গুঁড়া দুধ ১ কেজি | pkt
Fresh | Fresh Full Cream Milk Powder 500 g | ফ্রেশ গুঁড়া দুধ ৫০০ গ্রাম | pkt
Fresh | Fresh Full Cream Milk Powder 1 kg | ফ্রেশ গুঁড়া দুধ ১ কেজি | pkt
Aarong Dairy | Aarong Dairy Full Cream Milk Powder 500 g | আড়ং ডেইরি গুঁড়া দুধ ৫০০ গ্রাম | pkt
Nido | Nido Fortigrow Milk Powder 500 g | নিডো ফর্টিগ্রো গুঁড়া দুধ ৫০০ গ্রাম | pkt
Aarong Dairy | Aarong Dairy Pasteurized Milk 1 L | আড়ং ডেইরি তরল দুধ ১ লিটার | pkt
PRAN | PRAN Pasteurized Full Cream Milk 1 L | প্রাণ তরল দুধ ১ লিটার | pkt
PRAN | PRAN UHT Milk 500 ml | প্রাণ ইউএইচটি দুধ ৫০০ মিলি | pkt
PRAN | PRAN Low Fat UHT Milk 1 L | প্রাণ লো ফ্যাট ইউএইচটি দুধ ১ লিটার | pkt
Farm Fresh | Farm Fresh UHT Milk 500 ml | ফার্ম ফ্রেশ ইউএইচটি দুধ ৫০০ মিলি | pkt
Farm Fresh | Farm Fresh Mango Milk 250 ml | ফার্ম ফ্রেশ ম্যাংগো মিল্ক ২৫০ মিলি | pkt
Farm Fresh | Farm Fresh Chocolate Milk 250 ml | ফার্ম ফ্রেশ চকলেট মিল্ক ২৫০ মিলি | pkt
Aarong Dairy | Aarong Dairy Butter 200 g | আড়ং ডেইরি মাখন ২০০ গ্রাম | pcs
Milk Vita | Milk Vita Butter 200 g | মিল্ক ভিটা মাখন ২০০ গ্রাম | pcs
""",
    "beverages": """
Mirzapore | Ispahani Mirzapore Best Leaf Tea 400 g | ইস্পাহানি মির্জাপুর বেস্ট লিফ চা ৪০০ গ্রাম | pkt
Mirzapore | Ispahani Mirzapore Red Dust Tea 400 g | ইস্পাহানি মির্জাপুর রেড ডাস্ট চা ৪০০ গ্রাম | pkt
Mirzapore | Ispahani Mirzapore Tea Bag 50 pcs | ইস্পাহানি মির্জাপুর টি ব্যাগ ৫০টি | box
Blender's Choice | Ispahani Blender's Choice Black Tea 400 g | ইস্পাহানি ব্লেন্ডার্স চয়েস চা ৪০০ গ্রাম | pkt
Seylon | Seylon Family Blend Tea 400 g | সিলন ফ্যামিলি ব্লেন্ড চা ৪০০ গ্রাম | pkt
Kazi & Kazi | Kazi & Kazi Organic Tea 400 g | কাজী এন্ড কাজী চা ৪০০ গ্রাম | pkt
Nescafé | Nescafé Classic Jar 45 g | নেসক্যাফে ক্লাসিক জার ৪৫ গ্রাম | pcs
Nescafé | Nescafé Classic Jar 90 g | নেসক্যাফে ক্লাসিক জার ৯০ গ্রাম | pcs
Nescafé | Nescafé Classic Pouch 200 g | নেসক্যাফে ক্লাসিক পাউচ ২০০ গ্রাম | pkt
Horlicks | Horlicks Jar 500 g | হরলিক্স জার ৫০০ গ্রাম | pcs
Maltova | Maltova 400 g | মালটোভা ৪০০ গ্রাম | pcs
Sprite | Sprite 250 ml | স্প্রাইট ২৫০ মিলি | bottle
Fanta | Fanta Orange Can 250 ml | ফান্টা ক্যান ২৫০ মিলি | pcs
Pepsi | Pepsi 250 ml | পেপসি ২৫০ মিলি | bottle
Pepsi | Pepsi 1 L | পেপসি ১ লিটার | bottle
Pepsi | Pepsi 2 L | পেপসি ২ লিটার | bottle
7Up | 7Up Can 250 ml | সেভেন আপ ক্যান ২৫০ মিলি | pcs
7Up | 7Up 2 L | সেভেন আপ ২ লিটার | bottle
Mountain Dew | Mountain Dew 500 ml | মাউন্টেন ডিউ ৫০০ মিলি | bottle
Mojo | Mojo 250 ml | মোজো ২৫০ মিলি | bottle
Mojo | Mojo 1 L | মোজো ১ লিটার | bottle
Mojo | Mojo 2 L | মোজো ২ লিটার | bottle
Clemon | Clemon Can 250 ml | ক্লেমন ক্যান ২৫০ মিলি | pcs
Clemon | Clemon 2 L | ক্লেমন ২ লিটার | bottle
Speed | Speed Can 250 ml | স্পিড ক্যান ২৫০ মিলি | pcs
Royal Tiger | Royal Tiger Can 250 ml | রয়েল টাইগার ক্যান ২৫০ মিলি | pcs
Frutika | Frutika Mango 250 ml | ফ্রুটিকা ম্যাংগো ২৫০ মিলি | bottle
Frutika | Frutika Mango 500 ml | ফ্রুটিকা ম্যাংগো ৫০০ মিলি | bottle
Frooto | PRAN Frooto Mango 500 ml | প্রাণ ফ্রুটো ম্যাংগো ৫০০ মিলি | bottle
Mum | Mum Drinking Water 500 ml | মাম পানি ৫০০ মিলি | bottle
Mum | Mum Drinking Water 1.5 L | মাম পানি ১.৫ লিটার | bottle
Mum | Mum Drinking Water 2 L | মাম পানি ২ লিটার | bottle
Mum | Mum Drinking Water 5 L | মাম পানি ৫ লিটার | bottle
Kinley | Kinley Drinking Water 500 ml | কিনলে পানি ৫০০ মিলি | bottle
Aquafina | Aquafina Drinking Water 500 ml | অ্যাকুয়াফিনা পানি ৫০০ মিলি | bottle
Aquafina | Aquafina Drinking Water 1 L | অ্যাকুয়াফিনা পানি ১ লিটার | bottle
Super Fresh | Super Fresh Drinking Water 500 ml | সুপার ফ্রেশ পানি ৫০০ মিলি | bottle
""",
    "snacks": """
Olympic | Olympic Energy Plus Biscuit 62 g | অলিম্পিক এনার্জি প্লাস বিস্কুট ৬২ গ্রাম | pkt
Olympic | Olympic Energy Plus Biscuit 240 g | অলিম্পিক এনার্জি প্লাস বিস্কুট ২৪০ গ্রাম | pkt
Olympic | Olympic Tip Salted Biscuit 60 g | অলিম্পিক টিপ বিস্কুট ৬০ গ্রাম | pkt
Olympic | Olympic Nutty Peanut Biscuit 50 g | অলিম্পিক নাটি বিস্কুট ৫০ গ্রাম | pkt
Olympic | Olympic Lexus Vegetable Cracker 216 g | অলিম্পিক লেক্সাস ভেজিটেবল ক্র্যাকার ২১৬ গ্রাম | pkt
Olympic | Olympic Digestive Biscuit 110 g | অলিম্পিক ডাইজেস্টিভ বিস্কুট ১১০ গ্রাম | pkt
Olympic | Olympic Tim Tim Orange Biscuit 40 g | অলিম্পিক টিম টিম অরেঞ্জ বিস্কুট ৪০ গ্রাম | pkt
Haque | Haque Mr. Energy Biscuit 38 g | হক মিস্টার এনার্জি বিস্কুট ৩৮ গ্রাম | pkt
Haque | Haque Mr. Energy Biscuit 185 g | হক মিস্টার এনার্জি বিস্কুট ১৮৫ গ্রাম | pkt
Haque | Haque Mr. Cookie Butter Coconut Biscuit 35 g | হক মিস্টার কুকি বিস্কুট ৩৫ গ্রাম | pkt
Haque | Haque Mr. Cookie Butter Coconut Biscuit 175 g | হক মিস্টার কুকি বিস্কুট ১৭৫ গ্রাম | pkt
Danish | Danish Lexus Vegetable Cracker 180 g | ড্যানিশ লেক্সাস ভেজিটেবল ক্র্যাকার ১৮০ গ্রাম | pkt
Danish | Danish Milk Marie Biscuit 200 g | ড্যানিশ মিল্ক মেরি বিস্কুট ২০০ গ্রাম | pkt
Danish | Danish Doreo Chocolate Biscuit 140 g | ড্যানিশ ডোরিও চকলেট বিস্কুট ১৪০ গ্রাম | pkt
Bombay Sweets | Bombay Sweets Potato Crackers 28 g | বোম্বে সুইটস পটেটো ক্র্যাকার্স ২৮ গ্রাম | pkt
Bombay Sweets | Bombay Sweets Mr. Twist 22 g | বোম্বে সুইটস মিস্টার টুইস্ট ২২ গ্রাম | pkt
Bombay Sweets | Bombay Sweets Chanachur 150 g | বোম্বে সুইটস চানাচুর ১৫০ গ্রাম | pkt
Bombay Sweets | Bombay Sweets Chanachur 300 g | বোম্বে সুইটস চানাচুর ৩০০ গ্রাম | pkt
Bombay Sweets | Bombay Sweets BBQ Chanachur 150 g | বোম্বে সুইটস বিবিকিউ চানাচুর ১৫০ গ্রাম | pkt
Bombay Sweets | Bombay Sweets BBQ Chanachur 300 g | বোম্বে সুইটস বিবিকিউ চানাচুর ৩০০ গ্রাম | pkt
Bombay Sweets | Bombay Sweets Dalmoth Chanachur 65 g | বোম্বে সুইটস ডালমুঠ ৬৫ গ্রাম | pkt
Ruchi | Ruchi Jhal Chanachur 300 g | রুচি ঝাল চানাচুর ৩০০ গ্রাম | pkt
Ruchi | Ruchi BBQ Chanachur 500 g | রুচি বারবিকিউ চানাচুর ৫০০ গ্রাম | pkt
Ruchi | Ruchi Original Mix Chanachur 150 g | রুচি অরিজিনাল মিক্স চানাচুর ১৫০ গ্রাম | pkt
Ruchi | Ruchi Premium Mix Chanachur 100 g | রুচি প্রিমিয়াম মিক্স চানাচুর ১০০ গ্রাম | pkt
Ruchi | Ruchi BBQ Potato Crackers 20 g | রুচি বারবিকিউ পটেটো ক্র্যাকার্স ২০ গ্রাম | pkt
PRAN | PRAN Potato Cracker 15 g | প্রাণ পটেটো ক্র্যাকার ১৫ গ্রাম | pkt
Alpenliebe | Alpenliebe Creamfills Butter Toffee 80 pcs | অ্যালপেনলিবে ক্রিমফিলস ৮০টি | pkt
Juzt Jelly | Alpenliebe Juzt Jelly 14 pcs | অ্যালপেনলিবে জাস্ট জেলি ১৪টি | pkt
Mentos | Mentos Mint & Orange 40 pcs | মেন্টোস মিন্ট ও অরেঞ্জ ৪০টি | pkt
Cadbury | Cadbury Dairy Milk 23 g | ক্যাডবেরি ডেইরি মিল্ক ২৩ গ্রাম | pcs
Cadbury | Cadbury Dairy Milk Silk 60 g | ক্যাডবেরি ডেইরি মিল্ক সিল্ক ৬০ গ্রাম | pcs
""",
    "packaged-food": """
Maggi | Maggi 2-Minute Masala Noodles 8 pack | ম্যাগি মাসালা নুডলস ৮ প্যাক | pkt
Maggi | Maggi Masala Blast Noodles 8 pack | ম্যাগি মাসালা ব্লাস্ট নুডলস ৮ প্যাক | pkt
Mr. Noodles | Mr. Noodles Magic Masala 8 pack | মিস্টার নুডলস ম্যাজিক মাসালা ৮ প্যাক | pkt
Chopstick | Chopstick Deshi Masala Noodles 8 pack | চপস্টিক দেশি মাসালা নুডলস ৮ প্যাক | pkt
Chopstick | Chopstick Yummy Masala Noodles 12 pack | চপস্টিক ইয়ামি মাসালা নুডলস ১২ প্যাক | pkt
Foodie | Olympic Foodie Masala Noodles 520 g | অলিম্পিক ফুডি মাসালা নুডলস ৫২০ গ্রাম | pkt
Cocola | Cocola Cook Masala Noodles 300 g | কোকোলা কুক মাসালা নুডলস ৩০০ গ্রাম | pkt
Cocola | Cocola Egg Noodles 125 g | কোকোলা এগ নুডলস ১২৫ গ্রাম | pkt
PRAN | PRAN Tomato Sauce 340 g | প্রাণ টমেটো সস ৩৪০ গ্রাম | bottle
PRAN | PRAN Tomato Sauce 1 kg | প্রাণ টমেটো সস ১ কেজি | bottle
PRAN | PRAN Hot Tomato Sauce 340 g | প্রাণ হট টমেটো সস ৩৪০ গ্রাম | bottle
PRAN | PRAN Tomato Ketchup 340 g | প্রাণ টমেটো কেচাপ ৩৪০ গ্রাম | bottle
PRAN | PRAN Chilli Sauce 340 g | প্রাণ চিলি সস ৩৪০ গ্রাম | bottle
PRAN | PRAN Tamarind Sauce 340 g | প্রাণ তেঁতুল সস ৩৪০ গ্রাম | bottle
Ruchi | Ruchi Hot Tomato Sauce 200 g | রুচি হট টমেটো সস ২০০ গ্রাম | bottle
Ruchi | Ruchi Tomato Ketchup 350 g | রুচি টমেটো কেচাপ ৩৫০ গ্রাম | bottle
PRAN | PRAN Mango Pickle 400 g | প্রাণ আমের আচার ৪০০ গ্রাম | bottle
PRAN | PRAN Mixed Pickle 400 g | প্রাণ মিক্সড আচার ৪০০ গ্রাম | bottle
Ruchi | Ruchi Mixed Pickle 400 g | রুচি মিক্সড আচার ৪০০ গ্রাম | bottle
ACI Pure | ACI Pure Mixed Fruit Jam 500 g | এসিআই পিওর মিক্সড ফ্রুট জ্যাম ৫০০ গ্রাম | bottle
""",
    "frozen": """
Kazi Farms Kitchen | Kazi Farms Kitchen Plain Paratha 10 pcs | কাজী ফার্মস কিচেন পরোটা ১০টি | pkt
Kazi Farms Kitchen | Kazi Farms Kitchen Plain Paratha 20 pcs | কাজী ফার্মস কিচেন পরোটা ২০টি | pkt
Kazi Farms Kitchen | Kazi Farms Kitchen Spicy Chicken Nuggets 250 g | কাজী ফার্মস কিচেন স্পাইসি চিকেন নাগেটস ২৫০ গ্রাম | pkt
Kazi Farms Kitchen | Kazi Farms Kitchen Dal Puri 10 pcs | কাজী ফার্মস কিচেন ডালপুরি ১০টি | pkt
Golden Harvest | Golden Harvest Deshi Paratha 20 pcs | গোল্ডেন হারভেস্ট দেশি পরোটা ২০টি | pkt
Golden Harvest | Golden Harvest Mini Chicken Nuggets 300 g | গোল্ডেন হারভেস্ট মিনি চিকেন নাগেটস ৩০০ গ্রাম | pkt
Igloo | Igloo Vanilla Ice Cream 1 L | ইগলু ভ্যানিলা আইসক্রিম ১ লিটার | box
Igloo | Igloo Strawberry Ice Cream 1 L | ইগলু স্ট্রবেরি আইসক্রিম ১ লিটার | box
Igloo | Igloo Chocolate Ice Cream 500 ml | ইগলু চকলেট আইসক্রিম ৫০০ মিলি | box
Igloo | Igloo Vanilla Cup 100 ml | ইগলু ভ্যানিলা কাপ ১০০ মিলি | pcs
Igloo | Igloo Cornelli Classic Cone 115 ml | ইগলু কর্নেলি ক্লাসিক কোন ১১৫ মিলি | pcs
""",
    "baby-care": """
Cerelac | Cerelac 1 Rice with Milk 400 g | সেরেলাক ১ চাল ও দুধ ৪০০ গ্রাম | box
Cerelac | Cerelac 2 Apple & Cherry 400 g | সেরেলাক ২ আপেল ও চেরি ৪০০ গ্রাম | box
Lactogen | Lactogen 1 Infant Formula 180 g | ল্যাকটোজেন ১ শিশুখাদ্য ১৮০ গ্রাম | box
Lactogen | Lactogen 2 Follow-up Formula 180 g | ল্যাকটোজেন ২ শিশুখাদ্য ১৮০ গ্রাম | box
Lactogen | Lactogen 2 Follow-up Formula 350 g | ল্যাকটোজেন ২ শিশুখাদ্য ৩৫০ গ্রাম | box
Lactogen | Lactogen 3 Follow-up Formula 180 g | ল্যাকটোজেন ৩ শিশুখাদ্য ১৮০ গ্রাম | box
NeoCare | NeoCare Newborn Diaper 20 pcs | নিওকেয়ার নিউবর্ন ডায়াপার ২০টি | pkt
NeoCare | NeoCare Belt Diaper S 50 pcs | নিওকেয়ার বেল্ট ডায়াপার এস ৫০টি | pkt
NeoCare | NeoCare Belt Diaper M 50 pcs | নিওকেয়ার বেল্ট ডায়াপার এম ৫০টি | pkt
NeoCare | NeoCare Belt Diaper L 50 pcs | নিওকেয়ার বেল্ট ডায়াপার এল ৫০টি | pkt
NeoCare | NeoCare Belt Diaper XL 50 pcs | নিওকেয়ার বেল্ট ডায়াপার এক্সএল ৫০টি | pkt
Diapant | Bashundhara Diapant M 40 pcs | বসুন্ধরা ডায়াপ্যান্ট এম ৪০টি | pkt
Diapant | Bashundhara Diapant L 34 pcs | বসুন্ধরা ডায়াপ্যান্ট এল ৩৪টি | pkt
Diapant | Bashundhara Diapant XXL 24 pcs | বসুন্ধরা ডায়াপ্যান্ট এক্সএক্সএল ২৪টি | pkt
Supermom | Supermom Belt Diaper S 5 pcs | সুপারমম বেল্ট ডায়াপার এস ৫টি | pkt
Meril | Meril Baby Lotion 200 ml | মেরিল বেবি লোশন ২০০ মিলি | bottle
""",
    "personal-care": """
Lifebuoy | Lifebuoy Total Soap 150 g | লাইফবয় টোটাল সাবান ১৫০ গ্রাম | pcs
Lifebuoy | Lifebuoy Care Soap 150 g | লাইফবয় কেয়ার সাবান ১৫০ গ্রাম | pcs
Lux | Lux Soap 100 g | লাক্স সাবান ১০০ গ্রাম | pcs
Lux | Lux Soap 150 g | লাক্স সাবান ১৫০ গ্রাম | pcs
Dettol | Dettol Soap 75 g | ডেটল সাবান ৭৫ গ্রাম | pcs
Dettol | Dettol Soap 125 g | ডেটল সাবান ১২৫ গ্রাম | pcs
Savlon | Savlon Mild Antiseptic Soap 100 g | স্যাভলন মাইল্ড সাবান ১০০ গ্রাম | pcs
Meril | Meril Milk Soap 150 g | মেরিল মিল্ক সাবান ১৫০ গ্রাম | pcs
Meril | Meril Milk & Beli Soap 150 g | মেরিল মিল্ক ও বেলি সাবান ১৫০ গ্রাম | pcs
Sandalina | Sandalina Sandal & Rose Soap 100 g | স্যান্ডালিনা চন্দন ও গোলাপ সাবান ১০০ গ্রাম | pcs
Lifebuoy | Lifebuoy Total Handwash Refill 170 ml | লাইফবয় হ্যান্ডওয়াশ রিফিল ১৭০ মিলি | pkt
Lifebuoy | Lifebuoy Total Handwash Pump 200 ml | লাইফবয় হ্যান্ডওয়াশ পাম্প ২০০ মিলি | bottle
Dettol | Dettol Handwash Refill 170 ml | ডেটল হ্যান্ডওয়াশ রিফিল ১৭০ মিলি | pkt
Dettol | Dettol Handwash Pump 200 ml | ডেটল হ্যান্ডওয়াশ পাম্প ২০০ মিলি | bottle
Sunsilk | Sunsilk Black Shine Shampoo 170 ml | সানসিল্ক ব্ল্যাক শাইন শ্যাম্পু ১৭০ মিলি | bottle
Sunsilk | Sunsilk Black Shine Shampoo 330 ml | সানসিল্ক ব্ল্যাক শাইন শ্যাম্পু ৩৩০ মিলি | bottle
Sunsilk | Sunsilk Hair Fall Solution Shampoo 330 ml | সানসিল্ক হেয়ার ফল সলিউশন শ্যাম্পু ৩৩০ মিলি | bottle
Clear | Clear Men Cool Sport Menthol Shampoo 170 ml | ক্লিয়ার মেন কুল স্পোর্ট শ্যাম্পু ১৭০ মিলি | bottle
Clear | Clear Men Cool Sport Menthol Shampoo 330 ml | ক্লিয়ার মেন কুল স্পোর্ট শ্যাম্পু ৩৩০ মিলি | bottle
Clear | Clear Complete Active Care Shampoo 170 ml | ক্লিয়ার অ্যাকটিভ কেয়ার শ্যাম্পু ১৭০ মিলি | bottle
Dove | Dove Intense Repair Shampoo 450 ml | ডাভ ইনটেন্স রিপেয়ার শ্যাম্পু ৪৫০ মিলি | bottle
Parachute | Parachute Coconut Oil 95 ml | প্যারাসুট নারকেল তেল ৯৫ মিলি | bottle
Parachute | Parachute Coconut Oil 175 ml | প্যারাসুট নারকেল তেল ১৭৫ মিলি | bottle
Parachute | Parachute Coconut Oil 500 ml | প্যারাসুট নারকেল তেল ৫০০ মিলি | bottle
Parachute | Parachute Advansed Beliphool Oil 200 ml | প্যারাসুট অ্যাডভান্সড বেলিফুল তেল ২০০ মিলি | bottle
Jui | Jui Coconut Oil 200 ml | জুঁই নারকেল তেল ২০০ মিলি | bottle
Jui | Jui Coconut Oil 350 ml | জুঁই নারকেল তেল ৩৫০ মিলি | pcs
Pepsodent | Pepsodent Toothpaste 45 g | পেপসোডেন্ট টুথপেস্ট ৪৫ গ্রাম | pcs
Pepsodent | Pepsodent Toothpaste 190 g | পেপসোডেন্ট টুথপেস্ট ১৯০ গ্রাম | pcs
Closeup | Closeup Menthol Fresh Toothpaste 145 g | ক্লোজআপ মেনথল ফ্রেশ টুথপেস্ট ১৪৫ গ্রাম | pcs
Sensodyne | Sensodyne Fresh Mint Toothpaste 150 g | সেনসোডাইন ফ্রেশ মিন্ট টুথপেস্ট ১৫০ গ্রাম | pcs
Magic | Magic Tooth Powder 50 g | ম্যাজিক টুথ পাউডার ৫০ গ্রাম | pcs
Magic | Magic Herbal Toothpaste 100 g | ম্যাজিক হারবাল টুথপেস্ট ১০০ গ্রাম | pcs
Glow & Lovely | Glow & Lovely Multivitamin Cream 47 g | গ্লো অ্যান্ড লাভলী মাল্টিভিটামিন ক্রিম ৪৭ গ্রাম | pcs
Pond's | Pond's Bright Beauty Face Wash 100 g | পন্ডস ব্রাইট বিউটি ফেসওয়াশ ১০০ গ্রাম | pcs
Pond's | Pond's Pure Detox Face Wash 50 g | পন্ডস পিওর ডিটক্স ফেসওয়াশ ৫০ গ্রাম | pcs
Vaseline | Vaseline Healthy Bright Lotion 100 ml | ভ্যাসলিন হেলদি ব্রাইট লোশন ১০০ মিলি | bottle
Vaseline | Vaseline Petroleum Jelly 50 ml | ভ্যাসলিন পেট্রোলিয়াম জেলি ৫০ মিলি | pcs
Meril | Meril Petroleum Jelly 50 ml | মেরিল পেট্রোলিয়াম জেলি ৫০ মিলি | pcs
Kool | Kool Frosty Shaving Cream 50 g | কুল ফ্রস্টি শেভিং ক্রিম ৫০ গ্রাম | pcs
Kool | Kool Shaving Foam 200 ml | কুল শেভিং ফোম ২০০ মিলি | pcs
Kool | Kool After Shave Lotion 50 ml | কুল আফটার শেভ লোশন ৫০ মিলি | bottle
Gillette | Gillette Blue 2 Disposable Razor | জিলেট ব্লু ২ রেজার | pcs
Senora | Senora Regular Flow Panty 10 pcs | সেনোরা রেগুলার ফ্লো প্যান্টি ১০টি | pkt
Senora | Senora Regular Panty 15 pcs | সেনোরা রেগুলার প্যান্টি ১৫টি | pkt
Senora | Senora Regular Belt 15 pcs | সেনোরা রেগুলার বেল্ট ১৫টি | pkt
Senora | Senora Ultra-thin Heavy Flow 8 pcs | সেনোরা আল্ট্রা থিন হেভি ফ্লো ৮টি | pkt
Joya | Joya Sanitary Napkin Belt 8 pcs | জয়া স্যানিটারি ন্যাপকিন বেল্ট ৮টি | pkt
""",
    "household": """
Wheel | Wheel 2in1 Washing Powder 500 g | হুইল ওয়াশিং পাউডার ৫০০ গ্রাম | pkt
Wheel | Wheel 2in1 Washing Powder 1 kg | হুইল ওয়াশিং পাউডার ১ কেজি | pkt
Rin | Rin Advanced Detergent Powder 1 kg | রিন অ্যাডভান্সড ডিটারজেন্ট ১ কেজি | pkt
Surf Excel | Surf Excel Washing Powder 500 g | সার্ফ এক্সেল ওয়াশিং পাউডার ৫০০ গ্রাম | pkt
Surf Excel | Surf Excel Washing Powder 1 kg | সার্ফ এক্সেল ওয়াশিং পাউডার ১ কেজি | pkt
Chaka | Chaka Super White Detergent Powder 500 g | চাকা সুপার হোয়াইট ডিটারজেন্ট ৫০০ গ্রাম | pkt
Chaka | Chaka All-in-1 Washing Powder 1 kg | চাকা অল ইন ওয়ান ওয়াশিং পাউডার ১ কেজি | pkt
Vim | Vim Dishwashing Bar 300 g | ভিম বার ৩০০ গ্রাম | pcs
Vim | Vim Dishwashing Liquid Pouch 200 ml | ভিম লিকুইড পাউচ ২০০ মিলি | pkt
Vim | Vim Dishwashing Liquid 475 ml | ভিম লিকুইড ৪৭৫ মিলি | bottle
Harpic | Harpic Toilet Cleaner 200 ml | হারপিক টয়লেট ক্লিনার ২০০ মিলি | bottle
Harpic | Harpic Toilet Cleaner 500 ml | হারপিক টয়লেট ক্লিনার ৫০০ মিলি | bottle
Harpic | Harpic Toilet Cleaner 750 ml | হারপিক টয়লেট ক্লিনার ৭৫০ মিলি | bottle
Harpic | Harpic Toilet Cleaner 1 L | হারপিক টয়লেট ক্লিনার ১ লিটার | bottle
Lizol | Lizol Citrus Floor Cleaner 500 ml | লাইজল সাইট্রাস ফ্লোর ক্লিনার ৫০০ মিলি | bottle
Lizol | Lizol Floral Floor Cleaner 500 ml | লাইজল ফ্লোরাল ফ্লোর ক্লিনার ৫০০ মিলি | bottle
Lizol | Lizol Citrus Floor Cleaner 975 ml | লাইজল সাইট্রাস ফ্লোর ক্লিনার ৯৭৫ মিলি | bottle
ACI Aerosol | ACI Aerosol Insect Spray 475 ml | এসিআই অ্যারোসল ৪৭৫ মিলি | pcs
Mortein | Mortein Mosquito Aerosol 425 ml | মর্টিন অ্যারোসল ৪২৫ মিলি | pcs
Bashundhara | Bashundhara Toilet Tissue | বসুন্ধরা টয়লেট টিস্যু | pcs
Bashundhara | Bashundhara Toilet Tissue 4 rolls | বসুন্ধরা টয়লেট টিস্যু ৪ রোল | pkt
Bashundhara | Bashundhara Perfumed Facial Tissue 120 x 2 ply | বসুন্ধরা ফেসিয়াল টিস্যু ১২০ x ২ প্লাই | box
Bashundhara | Bashundhara Kitchen Towel 2 rolls | বসুন্ধরা কিচেন টাওয়েল ২ রোল | pkt
Fresh | Fresh Toilet Tissue 4 rolls | ফ্রেশ টয়লেট টিস্যু ৪ রোল | pkt
""",
    "stationery": """
Matador | Matador Orbit Ball Pen 12 pcs | ম্যাটাডোর অরবিট বলপেন ১২টি | box
Matador | Matador Hi-School Ball Pen 12 pcs | ম্যাটাডোর হাই-স্কুল বলপেন ১২টি | box
Matador | Matador Pin-Point Ball Pen 12 pcs | ম্যাটাডোর পিন-পয়েন্ট বলপেন ১২টি | box
Matador | Matador Woodmark Ball Pen 6 pcs | ম্যাটাডোর উডমার্ক বলপেন ৬টি | pkt
Matador | Matador Radiant Ball Pen 6 pcs | ম্যাটাডোর রেডিয়েন্ট বলপেন ৬টি | pkt
Matador | Matador i-teen Ball Pen 6 pcs | ম্যাটাডোর আই-টিন বলপেন ৬টি | pkt
Matador | Matador i-teen Gel Pen 6 pcs | ম্যাটাডোর আই-টিন জেল পেন ৬টি | pkt
Matador | Matador All-Time Ball Pen 6 pcs | ম্যাটাডোর অল-টাইম বলপেন ৬টি | pkt
Econo | Econo DX Ball Pen 10 pcs | ইকোনো ডিএক্স বলপেন ১০টি | pkt
Econo | Econo Ocean Ball Pen 5 pcs | ইকোনো ওশান বলপেন ৫টি | pkt
Faber-Castell | Faber-Castell 7420 HB Pencil 12 pcs | ফেবার-ক্যাসেল এইচবি পেন্সিল ১২টি | box
Bashundhara | Bashundhara A4 Paper 70 GSM | বসুন্ধরা এ৪ কাগজ ৭০ জিএসএম | pkt
Bashundhara | Bashundhara Legal Paper 80 GSM | বসুন্ধরা লিগ্যাল কাগজ ৮০ জিএসএম | pkt
Fresh | Fresh A4 Paper 80 GSM | ফ্রেশ এ৪ কাগজ ৮০ জিএসএম | pkt
""",
    "electrical": """
Super Star | Super Star LED Bulb 15 W Pin | সুপার স্টার এলইডি বাল্ব ১৫ ওয়াট পিন | pcs
Super Star | Super Star LED Bulb 15 W Screw | সুপার স্টার এলইডি বাল্ব ১৫ ওয়াট প্যাঁচ | pcs
Super Star | Super Star LED Bulb 18 W Pin | সুপার স্টার এলইডি বাল্ব ১৮ ওয়াট পিন | pcs
Super Star | Super Star LED Bulb 18 W Screw | সুপার স্টার এলইডি বাল্ব ১৮ ওয়াট প্যাঁচ | pcs
Transtec | Transtec Backup LED Bulb 12 W Screw | ট্রান্সটেক ব্যাকআপ এলইডি বাল্ব ১২ ওয়াট প্যাঁচ | pcs
Transtec | Transtec Bright LED Bulb 15 W Screw | ট্রান্সটেক ব্রাইট এলইডি বাল্ব ১৫ ওয়াট প্যাঁচ | pcs
Philips | Philips Stellar Bright LED 10 W Screw | ফিলিপস স্টেলার ব্রাইট এলইডি ১০ ওয়াট প্যাঁচ | pcs
Philips | Philips Stellar Bright LED 17 W Pin | ফিলিপস স্টেলার ব্রাইট এলইডি ১৭ ওয়াট পিন | pcs
Click | Click Pop Stick LED Bulb 12 W Pin | ক্লিক পপ স্টিক এলইডি বাল্ব ১২ ওয়াট পিন | pcs
Sunlite | Sunlite Heavy Duty AA Battery 2 pcs | সানলাইট এএ ব্যাটারি ২টি | pkt
Sunlite | Sunlite Heavy Duty AAA Battery 2 pcs | সানলাইট এএএ ব্যাটারি ২টি | pkt
Olympic | Olympic Heavy Duty AA Battery 2 pcs | অলিম্পিক এএ ব্যাটারি ২টি | pkt
Olympic | Olympic Heavy Duty AAA Battery 2 pcs | অলিম্পিক এএএ ব্যাটারি ২টি | pkt
Olympic | Olympic Gold AA Battery 2 pcs | অলিম্পিক গোল্ড এএ ব্যাটারি ২টি | pkt
""",
    "health": """
ORSaline-N | ORSaline-N 20 pcs | ওরস্যালাইন-এন ২০টি | box
Savlon | Savlon Antiseptic Liquid 56 ml | স্যাভলন অ্যান্টিসেপটিক ৫৬ মিলি | bottle
Savlon | Savlon Antiseptic Liquid 112 ml | স্যাভলন অ্যান্টিসেপটিক ১১২ মিলি | bottle
Savlon | Savlon Antiseptic Liquid 500 ml | স্যাভলন অ্যান্টিসেপটিক ৫০০ মিলি | bottle
Savlon | Savlon Antiseptic Liquid 1 L | স্যাভলন অ্যান্টিসেপটিক ১ লিটার | bottle
Dettol | Dettol Antiseptic Liquid 50 ml | ডেটল অ্যান্টিসেপটিক ৫০ মিলি | bottle
Dettol | Dettol Antiseptic Liquid 100 ml | ডেটল অ্যান্টিসেপটিক ১০০ মিলি | bottle
Dettol | Dettol Antiseptic Liquid 500 ml | ডেটল অ্যান্টিসেপটিক ৫০০ মিলি | bottle
Dettol | Dettol Antiseptic Liquid 750 ml | ডেটল অ্যান্টিসেপটিক ৭৫০ মিলি | bottle
""",
}


def _split(line: str, sep: str) -> list[str]:
    return [part.strip() for part in line.split(sep)]


# Brand -> manufacturer.
MANUFACTURERS: dict[str, str] = {
    brand: maker
    for maker, brands in (_split(line, "|") for line in _BRANDS.strip().splitlines())
    for brand in _split(brands, ",")
}
_BY_LOWER = {brand.lower(): maker for brand, maker in MANUFACTURERS.items()}


def manufacturer_of(brand: str | None) -> str | None:
    return _BY_LOWER.get((brand or "").strip().lower())


def branded_items(code: str, slug: str) -> list[dict]:
    """The branded items of one catalog category."""
    lines = _ITEMS.get(slug, "").strip().splitlines()
    return [
        {
            "sku": f"STD-{code}-B{n:03d}", "name_en": en, "name_bn": bn, "unit": unit,
            "brand": brand, "manufacturer": MANUFACTURERS[brand],
        }
        for n, (brand, en, bn, unit) in enumerate((_split(line, "|") for line in lines), start=1)
    ]
