"""Third review batch. Original simple pictograms, no external artwork."""
CATALOG=[
('calendar','time','تقويم','calendar date schedule'),('clock','time','ساعة','clock time hour'),('stopwatch','time','مؤقت','stopwatch timer'),('hourglass','time','ساعة رملية','hourglass wait'),('alarm','time','منبه','alarm wake'),
('bell','notification','جرس','bell notification alert'),('notification','notification','إشعار','notification unread badge'),('inbox','notification','وارد','inbox incoming'),('warning','symbols','تحذير','warning caution'),('info','symbols','معلومات','info information'),
('check','symbols','صح','check success done'),('close','symbols','إغلاق','close cross cancel'),('plus','symbols','إضافة','plus add'),('minus','symbols','ناقص','minus subtract'),('question','symbols','سؤال','question help'),
('arrow_up','shapes','سهم أعلى','arrow up increase'),('arrow_down','shapes','سهم أسفل','arrow down decrease'),('download','shapes','تنزيل','download save file'),('upload','shapes','رفع','upload send file'),('expand','shapes','توسيع','expand fullscreen'),
('smile','emotion','ابتسامة','smile happy'),('sad','emotion','حزن','sad unhappy'),('surprise','emotion','اندهاش','surprise wow'),('heart','emotion','قلب','heart love'),('star','emotion','نجمة','star favorite rating'),
('pencil','tools','قلم','pencil draw edit'),('brush','tools','فرشاة','brush paint art'),('crop','tools','اقتصاص','crop trim frame'),('ruler','tools','مسطرة','ruler measure length'),('wrench','tools','مفتاح صيانة','wrench repair tool'),
('trophy','results','كأس','trophy win award'),('medal','results','ميدالية','medal achievement'),('gauge','results','مؤشر أداء','gauge speed performance'),('percent','results','نسبة','percent discount rate'),('flag','results','علم','flag milestone finish'),
('store','buildings','متجر','store shop retail'),('office','buildings','مكتب','office building company'),('home','buildings','منزل','home house'),('warehouse','buildings','مخزن','warehouse storage logistics'),('hospital','buildings','مستشفى','hospital health clinic'),
('gift','products','هدية','gift present'),('box','products','صندوق','box package shipping'),('bottle','products','زجاجة','bottle product drink'),('tag','products','ملصق سعر','price tag label sale'),('cart','products','عربة تسوق','cart shopping checkout'),
('sun','weather','شمس','sun sunny weather'),('rain','weather','مطر','rain rainy weather'),('storm','weather','عاصفة','storm thunder weather'),('snow','weather','ثلج','snow winter weather'),('umbrella','weather','مظلة','umbrella rain protection')]


def geometry(key):
    import math
    s=[]
    def r(x,y,w,h,c='sand'):s.append(('rect',(x,y,w,h),c))
    def l(pts,c='sand',w=12):s.append(('line',(pts,w),c))
    def o(x,y,rad,c='sand'):s.append(('circle',(x,y,rad),c))
    def p(pts,c='sand'):s.append(('poly',pts,c))
    def arc(cx,cy,rx,ry,start,end,c='sand',w=12):l([(cx+rx*math.cos(a),cy+ry*math.sin(a)) for a in [start+(end-start)*i/40 for i in range(41)]],c,w)
    def cloud(y=235):
        for x,yy,rad in [(174,y,58),(250,y-43,78),(338,y,60)]:o(x,yy,rad)
        r(171,y-10,168,63)
    def arrow(up=True):
        pts=[(234,354),(278,354),(278,225),(341,225),(256,138),(171,225),(234,225)]
        p(pts if up else [(x,512-y) for x,y in pts],'mint')
    if key=='calendar':
        r(119,151,274,244);r(119,151,274,66,'coral')
        for x in [185,327]:r(x,123,15,67,'mint')
        for y in [255,307,359]:
            for x in [169,225,281,337]:r(x,y,22,20,'petrol')
    elif key in ['clock','stopwatch','alarm']:
        o(256,269,126);o(256,269,100,'petrol');l([(256,192),(256,269),(314,296)],'mint',13);o(256,269,10,'coral')
        if key=='stopwatch':r(229,100,54,24,'coral');r(247,124,18,27,'mint');l([(345,158),(368,135)],'coral',18)
        if key=='alarm':
            arc(165,148,46,35,math.pi,2*math.pi,'coral',22);arc(347,148,46,35,math.pi,2*math.pi,'coral',22);l([(169,372),(151,402)],'mint',16);l([(343,372),(361,402)],'mint',16)
    elif key=='hourglass':
        r(155,119,202,21,'mint');r(155,376,202,21,'mint');p([(175,149),(337,149),(316,219),(274,257),(316,297),(337,368),(175,368),(196,297),(238,257),(196,219)])
        p([(205,180),(307,180),(294,208),(256,242),(218,208)],'coral');p([(202,350),(256,289),(310,350)],'coral')
    elif key=='bell':
        p([(256+90*math.cos(a),238+91*math.sin(a)) for a in [math.pi+i*math.pi/40 for i in range(41)]]);r(166,233,180,91);p([(166,307),(346,307),(373,339),(139,339)]);o(256,365,22,'coral');r(247,123,18,29,'mint')
    elif key=='notification':
        r(119,156,274,213);r(146,198,156,15,'mint');r(146,239,213,12,'petrol');r(146,274,167,12,'petrol');o(374,157,47,'coral');o(374,157,15,'sand')
    elif key=='inbox':
        p([(153,166),(359,166),(405,308),(405,375),(107,375),(107,308)],'sand');p([(170,188),(342,188),(372,291),(313,291),(292,328),(220,328),(199,291),(140,291)],'petrol');l([(256,126),(256,249)],'mint',15);p([(220,219),(256,257),(292,219)],'mint')
    elif key=='warning':
        p([(256,119),(412,387),(100,387)],'sand');r(244,213,24,91,'coral');o(256,340,14,'coral')
    elif key in ['info','question']:
        o(256,256,139);o(256,256,111,'petrol')
        if key=='info':o(256,185,16,'coral');r(244,229,24,106,'mint')
        else:arc(256,211,46,42,math.pi,2*math.pi+.5,'mint',15);l([(296,231),(256,270),(256,288)],'mint',15);o(256,332,11,'coral')
    elif key in ['check','close','plus','minus']:
        o(256,256,135);o(256,256,107,'petrol')
        if key=='check':l([(184,256),(234,305),(333,205)],'mint',22)
        elif key=='close':l([(197,197),(315,315)],'coral',22);l([(315,197),(197,315)],'coral',22)
        else:
            l([(183,256),(329,256)],'mint',24)
            if key=='plus':l([(256,183),(256,329)],'mint',24)
    elif key in ['arrow_up','arrow_down']:arrow(key=='arrow_up')
    elif key in ['download','upload']:
        l([(133,319),(133,381),(379,381),(379,319)],'sand',19)
        if key=='download':l([(256,131),(256,305)],'mint',21);p([(205,267),(256,321),(307,267)],'mint')
        else:l([(256,321),(256,147)],'mint',21);p([(205,185),(256,131),(307,185)],'mint')
    elif key=='expand':
        for x,y,dx,dy in [(138,138,1,1),(374,138,-1,1),(138,374,1,-1),(374,374,-1,-1)]:l([(x+dx*70,y),(x,y),(x,y+dy*70)],'mint',19)
    elif key in ['smile','sad','surprise']:
        o(256,256,138)
        for x in [206,306]:o(x,222,13,'petrol')
        if key=='smile':arc(256,261,66,62,0,math.pi,'petrol',13)
        elif key=='sad':arc(256,333,63,49,math.pi,2*math.pi,'petrol',13)
        else:o(256,309,29,'coral');o(256,309,14,'petrol')
    elif key=='heart':
        # Mirrored analytic heart outline, sampled smoothly.
        pts=[]
        for i in range(160):
            a=2*math.pi*i/160
            pts.append((256+9*16*math.sin(a)**3,250-9*(13*math.cos(a)-5*math.cos(2*a)-2*math.cos(3*a)-math.cos(4*a))))
        p(pts,'coral')
    elif key=='star':
        p([(256+(143 if i%2==0 else 65)*math.sin(i*math.pi/5),256-(143 if i%2==0 else 65)*math.cos(i*math.pi/5)) for i in range(10)],'sand')
        o(256,256,26,'coral')
    elif key=='pencil':
        p([(154,321),(310,139),(362,184),(206,366)],'mint');p([(154,321),(206,366),(130,392)],'sand');p([(130,392),(137,368),(154,383)],'petrol');p([(310,139),(328,118),(380,163),(362,184)],'coral')
    elif key=='brush':
        # Upright paintbrush: rounded handle, ferrule and separated bristles.
        r(233,111,46,153,'mint');r(211,250,90,49,'coral')
        p([(211,297),(301,297),(310,377),(290,390),(276,377),(262,393),(248,378),(234,390),(202,379)],'sand')
        for x in [223,245,267,289]:l([(x,315),(x+2,365)],'petrol',5)
    elif key=='crop':
        l([(163,117),(163,348),(397,348)],'sand',22);l([(116,164),(348,164),(348,397)],'mint',22);l([(205,307),(307,205)],'coral',8)
    elif key=='ruler':
        r(119,171,274,171)
        for i,x in enumerate(range(145,381,31)):r(x,176,7,59 if i%2==0 else 34,'petrol')
        r(149,307,210,8,'mint')
    elif key=='wrench':
        # Jaw in a local orthogonal coordinate system: straight parallel flats.
        rt=math.sqrt(.5)
        def point(u,v):return (304+(u+v)*rt,210+(-u+v)*rt)
        l([point(-211,0),point(-34,0)],'sand',44)
        jaw=[(-64,-36),(-32,-65),(26,-65),(58,-40),(58,-27),(1,-27),(-13,-13),(-13,13),(1,27),(58,27),(58,40),(26,65),(-32,65),(-64,36)]
        p([point(u,v) for u,v in jaw],'sand')
        x,y=point(-211,0);o(x,y,22,'sand');o(x,y,9,'coral')
    elif key=='trophy':
        arc(184,198,57,65,math.pi/2,math.pi*1.5,'mint',18);arc(328,198,57,65,-math.pi/2,math.pi/2,'mint',18);r(175,126,162,160);l([(165,134),(184,134)],'mint',18);l([(328,134),(347,134)],'mint',18);l([(164,261),(185,261)],'mint',18);l([(327,261),(348,261)],'mint',18);p([(184,267),(328,267),(290,310),(222,310)]);r(245,299,22,68,'coral');r(193,368,126,26,'mint')
    elif key=='medal':
        p([(161,119),(223,119),(289,253),(229,277)],'mint');p([(289,119),(351,119),(284,277),(223,253)],'coral');o(256,310,90);o(256,310,63,'petrol');p([(256,264),(269,294),(303,299),(278,323),(283,356),(256,341),(229,356),(234,323),(209,299),(243,294)],'mint')
    elif key=='gauge':
        arc(256,307,136,136,math.pi,2*math.pi,'sand',26);l([(131,343),(381,343)],'mint',17);l([(256,307),(331,218)],'coral',17);o(256,307,22,'sand')
    elif key=='percent':
        l([(166,359),(346,153)],'coral',24)
        for x,y in [(183,181),(329,331)]:o(x,y,47);o(x,y,23,'petrol')
    elif key=='flag':
        l([(151,125),(151,395)],'mint',17);p([(161,135),(353,135),(322,198),(353,260),(161,260)],'sand');r(186,159,88,17,'coral')
    elif key in ['store','warehouse']:
        r(135,223,242,169);r(157,282,66,110,'petrol');r(253,282,98,65,'mint')
        if key=='store':
            p([(142,132),(370,132),(400,220),(112,220)],'sand')
            for x in [126,182,238,294,350]:r(x,184,35,57,'coral')
        else:p([(110,222),(256,122),(402,222)],'sand');r(238,269,119,123,'petrol');l([(250,293),(345,293)],'mint',7);l([(250,318),(345,318)],'mint',7)
    elif key in ['office','hospital']:
        r(148,121,216,279)
        if key=='hospital':r(217,148,78,78,'coral');r(246,160,20,54,'sand');r(229,177,54,20,'sand')
        for y in ([251,298] if key=='hospital' else [161,218,275]):
            for x in [177,237,297]:r(x,y,35,27,'mint')
        r(229,347,54,53,'petrol')
    elif key=='home':
        p([(105,245),(256,115),(407,245)],'coral');r(147,232,218,161);r(233,290,58,103,'petrol');r(174,265,40,47,'mint');r(313,265,27,47,'mint')
    elif key=='gift':
        r(125,222,262,173);r(112,192,288,52,'mint');r(241,192,31,203,'coral')
        arc(211,171,43,29,0,2*math.pi,'sand',15);arc(301,171,43,29,0,2*math.pi,'sand',15)
    elif key=='box':
        p([(126,191),(256,125),(386,191),(256,259)],'sand');p([(126,205),(246,270),(246,398),(126,329)],'mint');p([(266,270),(386,205),(386,329),(266,398)],'coral');l([(193,158),(320,226)],'petrol',16)
    elif key=='bottle':
        r(222,118,68,39,'coral');r(228,157,56,40,'sand');p([(228,191),(284,191),(316,228),(316,391),(196,391),(196,228)],'mint');r(206,268,100,77,'sand');o(256,305,23,'coral')
    elif key=='tag':
        p([(124,240),(240,124),(381,124),(397,140),(397,281),(281,397)],'sand');o(343,179,21,'petrol');l([(184,277),(277,184)],'mint',15);l([(214,307),(307,214)],'coral',15)
    elif key=='cart':
        l([(111,135),(146,135),(183,334),(365,334)],'sand',16);p([(159,185),(398,185),(371,290),(179,290)],'mint');l([(224,204),(234,272)],'petrol',7);l([(300,204),(297,272)],'petrol',7)
        o(211,378,23,'coral');o(343,378,23,'coral')
    elif key=='sun':
        o(256,256,82,'sand')
        for i in range(8):
            a=i*math.pi/4;l([(256+110*math.cos(a),256+110*math.sin(a)),(256+143*math.cos(a),256+143*math.sin(a))],'coral',13)
    elif key in ['rain','storm','snow']:
        cloud(225)
        if key=='rain':
            for x in [178,256,334]:l([(x,327),(x-20,374)],'mint',12)
        elif key=='storm':p([(258,284),(213,349),(252,349),(235,407),(303,326),(267,326)],'coral')
        else:
            for x in [180,256,332]:
                for a in [0,math.pi/3,2*math.pi/3]:l([(x-18*math.cos(a),353-18*math.sin(a)),(x+18*math.cos(a),353+18*math.sin(a))],'mint',6)
    elif key=='umbrella':
        pts=[(256+143*math.cos(a),264+128*math.sin(a)) for a in [math.pi+i*math.pi/48 for i in range(49)]];p(pts,'sand');l([(256,134),(256,366)],'coral',13);arc(231,366,25,26,0,math.pi,'coral',13);l([(256,138),(208,259)],'mint',7);l([(256,138),(304,259)],'mint',7)
    else:raise ValueError('unknown batch3 icon')
    return s
