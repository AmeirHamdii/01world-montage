"""Second candidate batch of original geometry; not approved production artwork."""
CATALOG = [
("social_video","social","فيديو اجتماعي","social video channel platform"),
("social_photo","social","صور اجتماعية","social photo gallery platform"),
("podcast","social","بودكاست","podcast broadcast audio"),
("like","social","إعجاب","like thumbs up engagement"),
("share","social","مشاركة","share social network"),
("bookmark","social","حفظ","bookmark save favorite"),
("scissors","editing","قص","scissors trim cut edit"),
("microphone","editing","ميكروفون","microphone voice record"),
("film","editing","شريط فيلم","film cinema footage"),
("sliders","editing","ضبط","sliders settings adjust controls"),
("layers","editing","طبقات","layers overlay composition"),
("waveform","editing","موجة صوت","waveform sound audio"),
("coffee","food","قهوة","coffee cafe cup"),
("burger","food","برجر","burger sandwich food"),
("pizza","food","بيتزا","pizza slice food"),
("chef","food","شيف","chef cook kitchen hat"),
("chip","technology","شريحة","chip processor hardware"),
("robot","technology","روبوت","robot AI assistant automation"),
("cloud","technology","سحابة","cloud hosting upload"),
("network","technology","شبكة","network nodes connect"),
("card","finance","بطاقة دفع","payment card credit debit"),
("coins","finance","عملات","coins cash money"),
("receipt","finance","فاتورة","receipt invoice bill"),
("bag","finance","حقيبة تسوق","shopping bag purchase ecommerce"),
("suitcase","travel","حقيبة سفر","suitcase travel luggage"),
("compass","travel","بوصلة","compass navigation travel"),
("map_pin","travel","مكان","map pin location destination"),
("plane","travel","طائرة","plane flight airport travel"),
("refresh","shapes","تحديث","refresh repeat reload loop"),
("link","shapes","رابط","link connection chain"),
]


def geometry(key):
    s=[]
    def r(x,y,w,h,c="sand"):s.append(("rect",(x,y,w,h),c))
    def l(pts,c="coral",w=10):s.append(("line",(pts,w),c))
    def o(x,y,rad,c="sand"):s.append(("circle",(x,y,rad),c))
    def p(pts,c="sand"):s.append(("poly",pts,c))
    import math
    if key=="social_video":
        r(105,151,302,216);r(121,167,270,184,"dark");p([(227,205),(227,312),(312,258)],"coral");r(155,391,202,12,"mint")
    elif key=="social_photo":
        r(110,114,292,292);r(126,130,260,260,"dark");o(195,200,29,"coral");p([(138,367),(222,254),(272,309),(312,267),(376,367)],"mint")
    elif key=="podcast":
        o(256,230,72,"sand");o(256,230,48,"petrol");o(256,230,23,"coral");r(243,299,26,87,"sand");r(195,382,122,17,"mint")
        for x in [116,158,354,396]:
            h=120 if x in [116,396] else 188;l([(x,230-h/2),(x,230+h/2)],"mint",12)
    elif key=="like":
        p([(200,247),(244,191),(258,145),(265,128),(278,123),(292,128),(304,141),(307,157),(296,220),(371,220),(388,224),(398,236),(400,251),(380,354),(375,368),(362,377),(346,380),(200,380)],"sand");r(116,247,66,133,"mint");o(149,350,7,"petrol")
    elif key=="share":
        l([(161,256),(345,153)],"sand",15);l([(161,256),(345,359)],"sand",15)
        for x,y,c in [(161,256,"coral"),(345,153,"mint"),(345,359,"mint")]:o(x,y,44,c)
    elif key=="bookmark":
        p([(159,121),(353,121),(353,398),(256,331),(159,398)],"sand");r(185,150,142,21,"mint");l([(213,224),(299,224)],"coral",13)
    elif key=="scissors":
        l([(201,305),(359,142)],"sand",18);l([(305,305),(153,142)],"sand",18);o(256,248,17,"coral")
        for x in [175,331]:o(x,337,50,"mint");o(x,337,26,"petrol")
    elif key=="microphone":
        r(209,117,94,177,"sand");r(229,137,54,20,"mint");r(229,176,54,10,"petrol");r(229,202,54,10,"petrol")
        l([(171,237),(171,287),(197,322),(256,336),(315,322),(341,287),(341,237)],"mint",16);l([(256,337),(256,386)],"coral",18);r(205,385,102,16,"sand")
    elif key=="film":
        r(110,125,292,270);r(154,153,204,214,"dark")
        for y in [148,197,246,295,344]:
            r(121,y,20,23,"petrol");r(371,y,20,23,"petrol")
        p([(222,204),(222,316),(310,260)],"coral")
    elif key=="sliders":
        for x,y,c in [(153,211,"mint"),(256,307,"coral"),(359,178,"sand")]:l([(x,126),(x,390)],"sand",10);r(x-28,y-31,56,62,c)
    elif key=="layers":
        for y,c in [(328,"mint"),(263,"coral"),(198,"sand")]:p([(109,y),(256,y-74),(403,y),(256,y+74)],c)
    elif key=="waveform":
        for i,h in enumerate([42,95,170,260,199,119,59]):r(115+i*42,256-h/2,22,h,"coral" if i==3 else "mint")
    elif key=="coffee":
        o(356,257,56,"sand");o(356,257,31,"petrol");r(127,192,211,154,"sand");r(142,205,180,22,"dark");r(116,364,256,16,"mint")
        for x in [177,235,291]:l([(x,167),(x-9,144),(x,120)],"coral",8)
    elif key=="burger":
        pts=[(256+140*math.cos(a),239+110*math.sin(a)) for a in [math.pi+i*math.pi/40 for i in range(41)]];p(pts,"sand")
        for x,y in [(190,192),(245,166),(305,190)]:r(x,y,17,6,"coral")
        r(113,249,286,22,"mint");p([(123,281),(389,281),(351,309),(303,296),(254,314),(201,296),(161,312)],"coral");r(124,319,264,22,"dark");r(116,354,280,37,"sand")
    elif key=="pizza":
        p([(119,150),(393,150),(256,400)],"sand");l([(123,151),(389,151)],"mint",25)
        for x,y in [(204,210),(297,210),(253,291)]:o(x,y,23,"coral")
    elif key=="chef":
        for x,y,rad in [(176,214,60),(256,174,74),(336,214,60)]:o(x,y,rad,"sand")
        r(164,219,184,135,"sand");r(164,336,184,31,"mint");l([(222,281),(222,318)],"coral",8);l([(289,281),(289,318)],"coral",8)
    elif key=="chip":
        for a in [155,207,259,311,363]:
            l([(a,105),(a,146)],"sand",10);l([(a,366),(a,407)],"sand",10);l([(105,a),(146,a)],"sand",10);l([(366,a),(407,a)],"sand",10)
        r(140,140,232,232,"mint");r(169,169,174,174,"dark");r(199,199,114,114,"coral")
    elif key=="robot":
        l([(256,125),(256,161)],"mint",10);o(256,111,15,"coral");r(133,161,246,198,"sand");r(151,192,210,87,"dark")
        for x in [207,305]:o(x,234,17,"mint")
        r(215,310,82,11,"coral");r(107,220,26,81,"mint");r(379,220,26,81,"mint")
    elif key=="cloud":
        for x,y,rad in [(170,274,63),(250,230,91),(346,279,61)]:o(x,y,rad,"sand")
        r(168,267,180,75,"sand");l([(256,364),(256,249)],"coral",15);p([(220,283),(256,243),(292,283)],"coral")
    elif key=="network":
        for x,y in [(147,156),(365,156),(147,356),(365,356)]:l([(256,256),(x,y)],"sand",10);o(x,y,31,"mint")
        o(256,256,53,"coral");o(256,256,23,"sand")
    elif key=="card":
        r(107,155,298,211,"sand");r(107,196,298,41,"dark");r(139,269,48,38,"coral");r(139,329,91,8,"petrol");r(257,329,111,8,"mint")
    elif key=="coins":
        # Single front-facing coin: visible edge, inset rim and currency stroke.
        o(268,268,134,"coral");o(251,250,134,"sand");o(251,250,111,"petrol");o(251,250,96,"mint")
        l([(251,182),(251,318)],"petrol",9)
        pts=[]
        def bez(a,b,c,d):
            for i in range(31):
                t=i/30;u=1-t
                pts.append((u**3*a[0]+3*u*u*t*b[0]+3*u*t*t*c[0]+t**3*d[0],u**3*a[1]+3*u*u*t*b[1]+3*u*t*t*c[1]+t**3*d[1]))
        bez((292,204),(266,178),(212,184),(213,221))
        bez((213,221),(213,255),(290,242),(290,280))
        bez((290,280),(290,315),(237,326),(210,297))
        l(pts,"petrol",13)
    elif key=="receipt":
        p([(155,120),(357,120),(357,391),(326,375),(295,391),(264,375),(233,391),(202,375),(171,391),(155,382)],"sand")
        for y in [175,214,253]:r(184,y,144,10,"petrol")
        r(184,306,71,15,"coral");r(285,306,43,15,"mint")
    elif key=="bag":
        r(134,195,244,202,"sand");l([(198,205),(198,150),(218,126),(294,126),(314,150),(314,205)],"mint",15);r(179,284,154,12,"coral")
    elif key=="suitcase":
        r(211,124,90,64,"mint");r(230,143,52,34,"petrol");r(119,179,274,196,"sand")
        for x in [173,320]:r(x,187,18,178,"coral")
        o(173,389,14,"mint");o(339,389,14,"mint")
    elif key=="compass":
        o(256,256,143,"sand");o(256,256,117,"petrol");p([(298,161),(278,278),(214,351),(234,234)],"coral");p([(298,161),(234,234),(278,278)],"mint");o(256,256,15,"sand")
        for x,y in [(256,127),(385,256),(256,385),(127,256)]:o(x,y,5,"coral")
    elif key=="map_pin":
        o(256,219,102,"sand");p([(167,264),(345,264),(256,405)],"sand");o(256,219,52,"coral");o(256,219,23,"petrol")
    elif key=="plane":
        p([(246,113),(268,113),(285,218),(400,288),(400,315),(282,282),(278,355),(321,381),(321,399),(256,384),(191,399),(191,381),(234,355),(230,282),(112,315),(112,288),(227,218)],"sand");r(248,172,17,85,"coral")
    elif key=="refresh":
        for start,c in [(math.pi*.12,"mint"),(math.pi*1.12,"sand")]:
            pts=[(256+116*math.cos(start+i*math.pi*.72/35),256+116*math.sin(start+i*math.pi*.72/35)) for i in range(36)];l(pts,c,19)
        p([(140,289),(190,310),(129,334)],"mint");p([(372,223),(322,202),(383,178)],"sand")
    elif key=="link":
        # Two curved interlocking chain links, with a clear open centre.
        def capsule(cx,cy,angle,col):
            pts=[]
            for offset,start in [(47,-math.pi/2),(-47,math.pi/2)]:
                for j in range(25):
                    a=start+j*math.pi/24
                    x=offset+47*math.cos(a);y=47*math.sin(a)
                    pts.append((cx+x*math.cos(angle)-y*math.sin(angle),cy+x*math.sin(angle)+y*math.cos(angle)))
            pts.append(pts[0]);l(pts,col,20)
        capsule(202,294,-math.pi/4,"sand")
        capsule(310,200,-math.pi/4,"mint")
        l([(222,274),(290,220)],"coral",16)
    else:raise ValueError("unknown candidate icon")
    return s
