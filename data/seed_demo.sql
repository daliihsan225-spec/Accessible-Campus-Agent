-- بيانات تجريبية مصطنعة (ليست قياسات حقيقية). تُحمَّل بالأمر: python -m src.db --seed
INSERT OR IGNORE INTO points VALUES
 (1,'Main Gate','gate',NULL,33.3000,44.4000),
 (2,'AI Engineering Faculty','building','هندسة الذكاء الاصطناعي',33.3008,44.4010),
 (3,'Cybersecurity Faculty','building','الأمن السيبراني',33.3015,44.4002),
 (4,'Third Faculty','building','كلية ثالثة (فيها مصعد)',33.3020,44.4015),
 (5,'Lab 2F (Third Faculty)','hall','كلية ثالثة (فيها مصعد)',33.3020,44.4015),
 (6,'AI Lab 101','hall','هندسة الذكاء الاصطناعي',33.3008,44.4011);
INSERT OR IGNORE INTO segments VALUES
 (1,1,2,'sidewalk',80),(2,2,3,'ramp',40),(3,1,3,'ramp',60),
 (4,3,4,'door',5),(5,2,4,'step',15),(6,4,5,'elevator',10),(7,2,6,'door',6);
INSERT OR IGNORE INTO measurements VALUES
 (1,NULL,NULL,150,NULL,NULL,'firm','Demo','2026-12-01'),
 (2,30,360,NULL,NULL,'yes','firm','Demo','2026-12-01'),
 (3,30,250,NULL,NULL,'yes','firm','Demo','2026-12-01'),
 (4,NULL,NULL,90,10,NULL,'firm','Demo','2026-12-01'),
 (6,NULL,NULL,110,NULL,NULL,'firm','Demo','2026-12-01');
INSERT OR IGNORE INTO fixes VALUES
 (1,3,'منحدر شديد الميل (12%)','medium',3,'open'),
 (2,5,'درج بلا بديل بين الكليتين','high',2,'open'),
 (3,7,'باب بلا قياس عرض','low',1,'open');
