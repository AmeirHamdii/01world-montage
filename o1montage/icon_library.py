"""First reviewed-candidate icon batch. Original code; this is not an exhaustive library."""
CATALOG = [
    ("growth", "business", "نمو", "growth revenue analytics"),
    ("marketing", "business", "تسويق", "marketing campaign megaphone"),
    ("briefcase", "business", "أعمال", "business work briefcase"),
    ("target", "business", "هدف", "target goal strategy"),
    ("idea", "business", "فكرة", "idea lightbulb creative"),
    ("website", "technology", "موقع", "website browser landing page"),
    ("code", "technology", "كود", "code development programming"),
    ("database", "technology", "قاعدة بيانات", "database storage server"),
    ("shield", "technology", "حماية", "shield security privacy"),
    ("chat", "communication", "محادثة", "chat message support"),
    ("mail", "communication", "بريد", "mail email envelope"),
    ("users", "communication", "فريق", "users team audience people"),
    ("wallet", "finance", "محفظة", "wallet money payment finance"),
    ("chart", "finance", "إحصائيات", "chart statistics report analytics"),
    ("camera", "editing", "كاميرا", "camera photo photography"),
    ("timeline", "editing", "تايم لاين", "timeline edit video montage"),
    ("headphones", "editing", "سماعات", "headphones audio sound"),
    ("restaurant", "food", "مطعم", "restaurant food fork spoon"),
    ("arrow", "shapes", "سهم", "arrow next direction"),
    ("play", "social", "تشغيل", "play video social media"),
]
from .icon_batch2 import CATALOG as BATCH2
CATALOG += BATCH2
from .icon_batch3 import CATALOG as BATCH3
CATALOG += BATCH3

CATEGORIES = {"business":"أعمال وتسويق", "technology":"تقنية وكود", "communication":"تواصل", "finance":"مال", "editing":"أدوات مونتاج", "food":"مطاعم وأكل", "shapes":"أسهم وأشكال", "social":"سوشيال", "travel":"سفر", "time":"تقويم ووقت", "notification":"إشعارات", "symbols":"علامات", "emotion":"مشاعر", "tools":"أدوات", "results":"قياسات ونتائج", "buildings":"مبان ومتاجر", "products":"منتجات وهدايا", "weather":"طقس"}


def search(query="", category=None):
    q=query.strip().lower()
    if category and category not in CATEGORIES:
        raise ValueError("unknown category")
    return [dict(id=k,category=c,arabic=ar,keywords=en) for k,c,ar,en in CATALOG
            if (not category or category==c) and (not q or q in (k+" "+ar+" "+en+" "+CATEGORIES[c]).lower())]


def geometry(key, p=1):
    p=min(1,max(0,p)); shapes=[]
    def rect(x,y,w,h,col="sand"):shapes.append(("rect",(x,y,w,h),col))
    def line(points,col="coral",width=10):shapes.append(("line",(points,width),col))
    def circle(x,y,r,col="sand"):shapes.append(("circle",(x,y,r),col))
    def poly(points,col="sand"):shapes.append(("poly",points,col))
    if key=="briefcase":
        rect(205,135,102,70,"mint");rect(224,153,64,45,"petrol")
        rect(105,187,302,193);rect(105,187,302,73,"mint");rect(235,242,42,49,"coral")
    elif key=="target":
        for r,c in [(139,"sand"),(104,"petrol"),(73,"mint"),(39,"coral")]:circle(250,260,r,c)
        line([(250,260),(365,145)],"sand",12);poly([(330,144),(387,123),(367,180)],"coral")
    elif key=="code":
        rect(90,145,332,240,"sand");rect(105,160,302,210,"dark")
        line([(205,220),(160,264),(205,307)],"mint",12)
        line([(308,220),(353,264),(308,307)],"coral",12)
        line([(275,207),(237,322)],"sand",11)
    elif key=="database":
        for y in [315,245,175]:
            rect(136,y,240,56,"mint")
            # circles rendered as broad polygons for a consistent cylinder silhouette
            import math
            pts=[(256+120*math.cos(i*math.pi/20),y+28*math.sin(i*math.pi/20)) for i in range(40)]
            poly(pts,"sand")
        for y in [205,275,345]:circle(339,y,6,"coral")
    elif key=="shield":
        poly([(256,115),(385,165),(369,300),(325,355),(256,398),(187,355),(143,300),(127,165)],"sand")
        poly([(256,145),(352,183),(339,289),(303,333),(256,363),(209,333),(173,289),(160,183)],"mint")
        line([(204,251),(244,290),(312,215)],"petrol",14)
    elif key=="chat":
        rect(112,141,288,206);poly([(153,325),(153,391),(229,337)],"sand")
        for x in [185,256,327]:circle(x,241,13,"coral" if x==256 else "petrol")
    elif key=="mail":
        rect(105,158,302,210);line([(112,168),(256,274),(400,168)],"petrol",11)
        line([(112,355),(209,273)],"mint",9);line([(400,355),(303,273)],"mint",9)
    elif key=="users":
        # Separate silhouettes: visible neck gaps and no overlapping bodies.
        for x,y,r,w,h,c in [(145,212,34,70,105,"mint"),(367,212,34,70,105,"mint"),(256,178,43,90,135,"sand")]:
            circle(x,y,r,c);rect(x-w/2,y+r+19,w,h,c)
        rect(248,258,16,32,"coral")
    elif key=="wallet":
        rect(108,158,292,218,"mint");rect(108,184,292,192,"sand")
        rect(295,242,119,76,"coral");circle(327,280,10,"dark")
        line([(130,171),(365,171)],"petrol",5)
    elif key=="chart":
        rect(114,119,284,286);rect(130,136,252,253,"dark")
        for x,h,c in [(164,76,"mint"),(230,128,"sand"),(296,190,"coral")]:rect(x,356-h*p,39,h*p,c)
        line([(151,364),(358,364)],"sand",5)
    elif key=="camera":
        rect(187,140,116,53,"mint");rect(106,183,300,196)
        circle(256,281,75,"petrol");circle(256,281,55,"mint");circle(256,281,33,"dark")
        circle(237,263,12,"sand");rect(347,204,34,22,"coral")
    elif key=="timeline":
        rect(95,137,322,252,"sand");rect(108,151,296,223,"dark")
        for y,w,c in [(193,232,"mint"),(253,168,"sand"),(313,201,"coral")]:rect(127,y,w,33,c)
        line([(281,169),(281,359)],"coral",6);poly([(267,166),(295,166),(281,184)],"coral")
    elif key=="headphones":
        import math
        pts=[(256+123*math.cos(a),263+123*math.sin(a)) for a in [math.pi+i*math.pi/30 for i in range(31)]]
        line(pts,"sand",25);rect(121,248,62,119,"mint");rect(329,248,62,119,"coral")
        rect(161,261,29,94,"sand");rect(322,261,29,94,"sand")
    elif key=="restaurant":
        # A cloche and plate are clear even at small sizes.
        circle(256,166,14,"coral")
        import math
        dome=[(256+128*math.cos(a),304+128*math.sin(a)) for a in [math.pi+i*math.pi/48 for i in range(49)]]
        poly(dome,"sand")
        line([(123,309),(389,309)],"mint",14)
        poly([(117,334),(395,334),(369,358),(143,358)],"sand")
        line([(172,276),(180,247),(201,225)],"coral",9)
    elif key=="arrow":
        # Balanced chevron head, short substantial shaft, no thin stem.
        poly([(108,211),(270,211),(270,137),(409,256),(270,375),(270,301),(108,301)],"sand")
        rect(123,227,108,58,"mint")
    elif key=="play":
        circle(256,256,141,"sand");circle(256,256,112,"petrol")
        poly([(228,182),(228,330),(341,256)],"coral")
    else:
        from .icon_batch2 import geometry as batch2_geometry
        if key in {x[0] for x in BATCH2}:
            return batch2_geometry(key)
        from .icon_batch3 import geometry as batch3_geometry
        return batch3_geometry(key)
    return shapes
