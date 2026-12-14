"""Amharic -> English dictionary for the language switch.

Amharic is written directly in the templates and wrapped in {% tr "..." %}.
When the user switches to English, the text is looked up here.
A missing entry simply stays in Amharic.
Messages built in Python use "Amharic||English" and are split by the tr filter.
"""

EN = {
    # Brand and menu
    "በኩር ባስ": "Bekur Bus",
    "ትኬት ሽያጭ": "Sell tickets",
    "ትኬቶች": "Tickets",
    "ክፍያ ማረጋገጫ": "Confirm payments",
    "አስተዳዳሪ": "Admin",
    "ውጣ": "Log out",
    # Login and branch
    "መግቢያ": "Login",
    "የትኬት ቢሮ መግቢያ": "Ticket office login",
    "የተጠቃሚ ስም": "Username",
    "የይለፍ ቃል": "Password",
    "ግባ": "Log in",
    "የተጠቃሚ ስም ወይም የይለፍ ቃል ትክክል አይደለም።": "Wrong username or password.",
    "ብዙ ጊዜ ተሳስተዋል። ከ15 ደቂቃ በኋላ እንደገና ይሞክሩ።": "Too many wrong attempts. Try again in 15 minutes.",
    "ቅርንጫፍ": "Branch",
    "ቅርንጫፍ ይምረጡ": "Choose a branch",
    "ቀጥል": "Continue",
    # Admin and errors
    "የአስተዳዳሪ ገጽ": "Admin page",
    "ይህን ገጽ ማየት የሚችሉት አስተዳዳሪዎች ብቻ ናቸው።": "Only administrators can see this page.",
    "መስመርና ዋጋ፣ ተጠቃሚዎች እና ሪፖርቶች እዚህ ይጨመራሉ።": "Routes and price, users and reports will be added here.",
    "ፈቃድ የለዎትም": "No permission",
    "ይህ ገጽ ለአስተዳዳሪ ብቻ ነው።": "This page is for the administrator only.",
    "ወደ መነሻ ገጽ ይመለሱ": "Back to the start page",
    # Selling screen
    "ቀን": "Date",
    "መስመር": "Route",
    "የመነሻ ሰዓት": "Departure time",
    "ሾፌር": "Driver",
    "በር": "Door",
    "ባዶ ወንበር": "seats free",
    "ባዶ": "Free",
    "የተመረጠ": "Selected",
    "ክፍያ ያልተረጋገጠ": "Awaiting payment",
    "ተከፍሏል": "Paid",
    "የተሳፋሪ ዝርዝር": "Passenger list",
    "ክፈት": "Open",
    "አውቶቡሱ ተነስቷል፤ ሽያጭ ተዘግቷል።": "The bus has left; sales are closed.",
    "ወንበር": "Seat",
    "የሚከፈል": "To pay",
    "የደረሰኝ ቁጥር": "Receipt number",
    "የተሳፋሪ ሙሉ ስም": "Passenger full name",
    "ስልክ ቁጥር": "Phone number",
    "የክፍያ ዘዴ": "Payment method",
    "ጥሬ ገንዘብ": "Cash",
    "የኦንላይን ዝውውር": "Online transfer",
    "ዝውውር": "Transfer",
    "የዝውውር ማረጋገጫ ቁጥር": "Transfer reference number",
    "ትኬት ቁረጥ": "Issue ticket",
    "መስመር ወይም የመነሻ ሰዓት አልተመዘገበም።": "No route or departure time is set up.",
    "ያሂዱ።": "Run it.",
    # Ticket
    "ትኬት": "Ticket",
    "ዋጋ": "Price",
    "ሁኔታ": "Status",
    "የሸጠው": "Sold by",
    "የተቆረጠበት፦": "Issued:",
    "ክፍያ ያረጋገጠው፦": "Payment confirmed by:",
    "አትም": "Print",
    "አዲስ ትኬት ሽጥ": "Sell a new ticket",
    "ሰርዝ / ገንዘብ መልስ": "Cancel / refund",
    "ተሰርዟል": "Cancelled",
    "ተሰርዟል (ገንዘብ አልተመለሰም)": "Cancelled (no refund)",
    "ተመልሷል": "refunded",
    "ምክንያት፦": "Reason:",
    "የሰረዘው፦": "Cancelled by:",
    # Ticket list
    "በደረሰኝ ቁጥር፣ ስም፣ ስልክ ወይም የዝውውር ቁጥር ፈልግ": "Search by receipt number, name, phone or transfer reference",
    "የጉዞ ቀን": "Travel date",
    "ፈልግ": "Search",
    "ደረሰኝ ቁ": "Receipt no",
    "ተሳፋሪ": "Passenger",
    "ጉዞ": "Trip",
    "ክፍያ": "Payment",
    "ገንዘብ ተመልሷል": "Refunded",
    "በቅርብ የተሸጡት 200 ትኬቶች ይታያሉ። ለተጨማሪ ይፈልጉ።": "Showing the latest 200 tickets. Search to find more.",
    "ምንም ትኬት አልተገኘም።": "No tickets found.",
    # Payments
    "ያልተረጋገጡ የኦንላይን ክፍያዎች": "Unconfirmed online payments",
    "የባንክ መልዕክት ሲደርስ የዝውውር ቁጥሩንና መጠኑን አመሳክረው «ገንዘቡ ገብቷል» ይጫኑ።":
        "When the bank message arrives, match the reference number and amount, then press “Money received”.",
    "በዝውውር ቁጥር፣ ስልክ ወይም ስም ፈልግ": "Search by reference, phone or name",
    "የዝውውር ቁጥር": "Transfer reference",
    "መጠን": "Amount",
    "ገንዘቡ ገብቷል": "Money received",
    "አልተገኘም።": "not found.",
    "ያልተረጋገጠ ክፍያ የለም።": "No unconfirmed payments.",
    # Cancel
    "ትኬት ሰርዝ": "Cancel ticket",
    "ሰርዝ": "cancel",
    "መሰረዝ ብቻ": "Cancel only",
    "ገንዘብ አይመለስም።": "No money is returned.",
    "ተሳፋሪው አይጓዝም": "Passenger not travelling",
    "ይመለሳል": "refunded",
    "ገንዘቡን ለተሳፋሪው ይስጡ።": "Give the money back to the passenger.",
    "ክፍያው ስላልተረጋገጠ ገንዘብ አይመለስም።": "The payment was never confirmed, so no money is returned.",
    "ምክንያት": "Reason",
    "ከተሰረዘ በኋላ ወንበሩ ወዲያውኑ ለሽያጭ ይመለሳል። ማን እንደሰረዘው ይመዘገባል።":
        "After cancelling, the seat goes back on sale at once. Who cancelled it is recorded.",
    "ትኬቱን ሰርዝ": "Cancel the ticket",
    "ተመለስ": "Back",
    # Daily report (admin page)
    "የዕለት ሪፖርት": "Daily report",
    "የሽያጭ ቀን": "Sale day",
    "አሳይ": "Show",
    "የተሸጡ ትኬቶች": "Tickets sold",
    "በጥሬ ገንዘብ የገባ": "Cash received",
    "በዝውውር የገባ (የተረጋገጠ)": "Transfers received (confirmed)",
    "የተመለሰ ገንዘብ": "Refunds paid",
    "የተጣራ ገቢ": "Net income",
    "ያልተረጋገጠ ዝውውር": "Unconfirmed transfers",
    "በዚህ ቀን ከተሸጡት": "from tickets sold this day",
    "በቅርንጫፍ": "By branch",
    "በሰራተኛ": "By staff member",
    "ሰራተኛ": "Staff",
    "ተመላሽ": "Refunds",
    "የተጣራ": "Net",
    "ጠቅላላ": "Total",
    "ገንዘብ የሚቆጠረው ስራውን በሰራው ሰው ነው፦ ሽያጭ በሸጠው፣ ዝውውር ባረጋገጠው፣ ተመላሽ በመለሰው።":
        "Money is counted for the person who did the action: sales for the seller, transfers for the confirmer, refunds for whoever paid them back.",
    "የእንቅስቃሴ መዝገብ": "Activity log",
    "ሰዓት": "Time",
    "ተግባር": "Action",
    "ደረሰኝ": "Receipt",
    "በዚህ ቀን ምንም እንቅስቃሴ የለም።": "No activity on this day.",
    "መስመርና ዋጋ": "Routes and price",
    "የትኬት ዋጋ (ብር)": "Ticket price (ETB)",
    "ተመላሽ (ብር)": "Refund (ETB)",
    "አስቀምጥ": "Save",
    "አዲስ ዋጋ ለሚቀጥሉት ሽያጮች ብቻ ይሰራል። የተሸጡ ትኬቶች አይቀየሩም።":
        "A new price applies to new sales only. Tickets already sold do not change.",
    "ሪፖርት": "Report",
    # Password change
    "የይለፍ ቃል ቀይር": "Change password",
    "የአሁኑ የይለፍ ቃል": "Current password",
    "አዲስ የይለፍ ቃል": "New password",
    "አዲሱን የይለፍ ቃል ይድገሙ": "Repeat the new password",
    "ቢያንስ 8 ፊደል ወይም ቁጥር፤ ቁጥር ብቻ ወይም በጣም የተለመደ መሆን የለበትም።":
        "At least 8 characters; not only numbers and not a common password.",
    # Form errors (from forms.py)
    "የደረሰኝ ቁጥር ያስገቡ።": "Enter the receipt number.",
    "ይህ የደረሰኝ ቁጥር ቀደም ብሎ ጥቅም ላይ ውሏል።": "This receipt number has already been used.",
    "በአውቶቡሱ ካርታ ላይ ወንበር ይምረጡ።": "Choose a seat on the bus plan.",
    "የተሳፋሪውን ሙሉ ስም ያስገቡ።": "Enter the passenger's full name.",
    "ስልክ ቁጥር ያስገቡ።": "Enter a phone number.",
    "ትክክለኛ ስልክ ቁጥር ያስገቡ።": "Enter a valid phone number.",
    "የዝውውር ማረጋገጫ ቁጥር ያስገቡ።": "Enter the transfer reference number.",
    "ይህ የዝውውር ቁጥር ቀደም ብሎ ተመዝግቧል።": "This transfer reference has already been used.",
    "የመሰረዣውን ምክንያት ይጻፉ።": "Write the reason for cancelling.",
    "ክፍያው ያልተረጋገጠ ትኬት ገንዘብ አይመለስለትም።": "A ticket whose payment was never confirmed cannot be refunded.",
}


ACTIONS = {
    "login": ("ገባ", "Logged in"),
    "sold": ("ትኬት ሸጠ", "Sold ticket"),
    "payment_confirmed": ("ክፍያ አረጋገጠ", "Confirmed payment"),
    "cancelled": ("ትኬት ሰረዘ", "Cancelled ticket"),
    "refunded": ("ሰርዞ ገንዘብ መለሰ", "Cancelled and refunded"),
    "password_changed": ("የይለፍ ቃል ቀየረ", "Changed password"),
}


def bi(am, en):
    """A message in both languages; the template shows the right half."""
    return f"{am}||{en}"


def translate(text, lang):
    text = str(text)
    if "||" in text:
        am, en = text.split("||", 1)
        return en if lang == "en" else am
    if lang == "en":
        return EN.get(text, text)
    return text
