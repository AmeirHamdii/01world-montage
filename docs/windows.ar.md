# التثبيت على ويندوز

1. نزّل Python 3.10 أو أحدث من python.org وعلّم "Add python.exe to PATH".
2. نزّل فولدر المشروع (zip) وفكّه، مثلا `C:\01world-montage`.
3. افتح PowerShell جوه الفولدر واكتب:
   `powershell -ExecutionPolicy Bypass -File install.ps1`
   بيلاقي Python وبيعمل `.venv` وبيسطّب كل حاجة وبيكتب `01world-montage.cmd` وبيشغّل `doctor`. لو خطوة فشلت بيقف وبيقول أنهي واحدة.
4. اتأكد: `.\01world-montage.cmd doctor` وبعدين `.\01world-montage.cmd --help`.
5. كل الأوامر بكل خياراتها: [COMMANDS.md](COMMANDS.md).

ملاحظات
- ffmpeg مدمج. وصل الحروف العربية بيشتغل على ويندوز من غير تثبيت إضافي.
- مشاهد الـ3D اختيارية وبتحتاج Blender (مجاني).
- بصراحة: الـinstaller اتكتب بعناية لكن لسه ما اتجرّبش على جهاز ويندوز حقيقي. لو أي خطوة فشلت ابعت سطر FAILED الأحمر.
