# Teach2Reach — تطبيقة مرافقة التلميذ في المنزل (سابعة أساسي - رياضيات)

> **Challenge IEEE ISET Bizerte (CIS x WIE):** *Alone with the Homework — Every learner, everywhere.*

## 1. المشكلة والفئة المستهدفة (Problem & Persona)
في تونس، يواجه تلاميذ المرحلة الإعدادية (مثل **ياسين، 12 سنة، سابعة أساسي**) صعوبات عند مراجعة دروسهم مساءً بمفردهم دون وجود أستاذ أو وليّ متفرغ، مع ضعف أو انعدام الاتصال بالإنترنت وأجهزة محدودة الإمكانيات. النتيجة غالباً ما تكون الاستسلام أو نقل الإجابة الجاهزة دون فهم.

**Teach2Reach** هو مساعد بيداغوجي تكيفي يعمل **100% دون إنترنت (Offline-First)**، يرافق التلميذ خطوة بخطوة لفهم أخطائه وبناء استقلاليته دون إعطائه الحل الجاهز مباشرة.

## 2. الميزات البيداغوجية والتقنية (Core Features)
* **محقق الأخطاء (Mistake Detective):** يحلل الإجابات الخاطئة كفرضيات تربوية (*«يبدو أنك...»*) لا كحكم قاطع، ويكتشف الخلط الشائع (مثل ضرب الأساس في الدليل `a×n` بدل القوة `aⁿ`، نسيان ضلع في المحيط، أو إغفال حد في الحساب الذهني) ليقدم تنبيهاً مخصصاً.
* **تمارين التحقق المتماثلة (Isomorphic Transfer Exercises):** بعد حل كل تمرين أو الاطلاع على إصلاحه، يولّد النظام تمريناً جديداً عشوائياً بنفس البنية والمهارة بأرقام مختلفة للتأكد من الفهم الحقيقي وليس الحفظ.
* **محرك إتقان تكيفي مفسّر (Explainable Adaptive Engine):** يقيّم مستوى التلميذ في كل محور (`غير مكتسب`، `في طور الاكتساب`، `مكتسب`) بناءً على المحاولات والتلميحات ونجاح تمارين التحقق، ويقترح النشاط الأنسب تالياً.
* **تلميحات متدرجة وإصلاح مقفل:** 3 تلميحات توجيهية قبل فتح الإصلاح المفصل (الذي يظل مقفلاً حتى يقوم التلميذ بمحاولة حقيقية).
* **لوحة متابعة التقدم (SQLite Persistence & Privacy-by-Design):** حفظ محلي مجهول الهوية للتقدم دون جمع أي بيانات شخصية للأطفال.
* **دعم كامل للعربية والعمل دون إنترنت:** واجهة RTL متكاملة، فيديوهات شرح محلية (`media/*.mp4`)، وصفر مكتبات خارجية.

## 3. ملخص التحسينات المنجزة (Modifications Summary)

| Problème initial | Modification réalisée | Bénéfice pédagogique ou technique |
| :--- | :--- | :--- |
| Réponses incorrectes traitées par un message générique statique | Ajout du module **Mistake Detective** (`adaptive_engine.py`) basé sur l'analyse AST et des règles pédagogiques | Diagnostic ciblé des confusions fréquentes sans donner la réponse directe |
| Risque de mémorisation des 9 exercices fixes | Générateur dynamique d'**exercices de transfert isomorphes** | Vérification de l'acquisition réelle de la compétence |
| Progression perdue à la fermeture de l'application | Persistance locale anonyme dans **SQLite** (`database.py`, table `progress`) | Suivi continu des acquis et détection des erreurs récurrentes |
| Absence de vision globale pour l'élève | Ajout d'une **لوحة متابعة التقدم** (Dashboard) et recommandation explicable | Autonomisation de l'élève de 12 ans et guidage personnalisé |

## 4. التشغيل (Installation & Run)
* **المتطلبات:** Python 3.8+ (مع مكتبة `tkinter` القياسية) — **لا حاجة لتثبيت أي مكتبات خارجية ولا للاتصال بالإنترنت.**
* **ويندوز:** انقر مرتين على `launch.bat`
* **لينكس / ماك:**
  ```bash
  python3 app.py
