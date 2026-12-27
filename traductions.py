"""Allemand, russe, chinois, japonais, arabe. Une clé absente s'affiche en anglais."""
CODES = ("de", "ru", "zh", "ja", "ar")
# clé~de~ru~zh~ja~ar
TABLE = r"""
op_disks~Datenträgerzustand~Состояние дисков~磁盘健康~ディスクの状態~صحة الأقراص
op_restore~Wiederherstellungspunkt~Точка восстановления~还原点~復元ポイント~نقطة استعادة
op_clean~Temporäre Dateien löschen~Очистка временных файлов~清理临时文件~一時ファイル削除~تنظيف الملفات المؤقتة
op_bin~Papierkorb leeren~Очистить корзину~清空回收站~ごみ箱を空にする~إفراغ سلة المحذوفات
op_dns~DNS-Cache leeren~Очистить кэш DNS~刷新 DNS 缓存~DNS キャッシュ消去~مسح ذاكرة DNS
op_info~Systeminformationen~Сведения о системе~系统信息~システム情報~معلومات النظام
op_space~Speicherplatz~Место на диске~磁盘空间~ディスク容量~مساحة القرص
op_updates~Nach Updates suchen~Проверить обновления~检查更新~更新を確認~البحث عن تحديثات
op_startup~Autostart-Programme~Автозагрузка~启动项~スタートアップ~برامج بدء التشغيل
op_repair~🛠 chkdsk /f /r beim Neustart planen~🛠 Запланировать chkdsk /f /r~🛠 重启时运行 chkdsk /f /r~🛠 再起動時に chkdsk /f /r~🛠 جدولة chkdsk /f /r عند إعادة التشغيل
op_upgrade~⬆ Auswählen und aktualisieren…~⬆ Выбрать и обновить…~⬆ 选择并更新…~⬆ 選択して更新…~⬆ اختيار وتحديث…
op_delete~🗑 Dateien zum Löschen wählen…~🗑 Выбрать файлы для удаления…~🗑 选择要删除的文件…~🗑 削除するファイルを選択…~🗑 اختيار ملفات للحذف…
titre_upgrade~Updates~Обновления~更新~更新~التحديثات
complet~🚀 Komplette Wartung~🚀 Полное обслуживание~🚀 完整维护~🚀 フルメンテナンス~🚀 صيانة كاملة
arret~⏹ Nach diesem Schritt stoppen~⏹ Остановить после шага~⏹ 当前步骤后停止~⏹ 現在の手順後に停止~⏹ التوقف بعد الخطوة الحالية
pret~Bereit~Готово~就绪~準備完了~جاهز
en_cours~Läuft: {nom}~Выполняется: {nom}~正在运行：{nom}~実行中: {nom}~قيد التشغيل: {nom}
bilan~Ergebnis~Итог~结果~結果~الملخص
reglages~Einstellungen~Настройки~设置~設定~الإعدادات
langue~Sprache~Язык~语言~言語~اللغة
theme~Design~Тема~主题~テーマ~المظهر
clair~Hell~Светлая~浅色~ライト~فاتح
sombre~Dunkel~Тёмная~深色~ダーク~داكن
notifications~Benachrichtigungen~Уведомления~通知~通知~الإشعارات
etapes~Schritte der Wartung~Шаги обслуживания~完整维护步骤~メンテナンスの手順~خطوات الصيانة
enregistrer~💾 Protokoll speichern~💾 Сохранить журнал~💾 保存日志~💾 ログを保存~💾 حفظ السجل
journal~Protokoll~Журнал~日志~ログ~السجل
grp_nettoyage~Bereinigung~Очистка~清理~クリーンアップ~التنظيف
grp_reparation~Prüfen und reparieren~Проверка и ремонт~检查与修复~チェックと修復~الفحص والإصلاح
grp_outils~Werkzeuge~Инструменты~工具~ツール~الأدوات
annuler~Abbrechen~Отмена~取消~キャンセル~إلغاء
supprimer~Löschen…~Удалить…~删除…~削除…~حذف…
mettre_a_jour~Aktualisieren~Обновить~更新~更新~تحديث
tout_cocher~Alle auswählen~Выбрать все~全选~すべて選択~تحديد الكل
tout_decocher~Alle abwählen~Снять все~全不选~すべて解除~إلغاء تحديد الكل
masquer_ms~Microsoft-Einträge ausblenden~Скрыть элементы Microsoft~隐藏 Microsoft 项目~Microsoft の項目を隠す~إخفاء عناصر Microsoft
appliquer~Übernehmen~Применить~应用~適用~تطبيق
defaire~Änderungen rückgängig~Отменить мои изменения~撤销我的更改~変更を元に戻す~التراجع عن تغييراتي
actualiser~Neu laden~Обновить список~刷新~再読み込み~إعادة تحميل
fermer~Schließen~Закрыть~关闭~閉じる~إغلاق
colonnes~Name|Herausgeber|Quelle|Befehl~Имя|Издатель|Источник|Команда~名称|发布者|来源|命令~名前|発行元|種類|コマンド~الاسم|الناشر|المصدر|الأمر
recherche~Suche läuft…~Поиск…~正在搜索…~検索中…~جارٍ البحث…
fait~Fertig. Zum Prüfen neu starten.~Готово. Перезагрузите для проверки.~完成。请重启后检查。~完了。再起動して確認してください。~تم. أعد التشغيل للتحقق.
oui~Ja~Да~是~はい~نعم
non~Nein~Нет~否~いいえ~لا
confirmer_bin~Papierkorb endgültig leeren?~Безвозвратно очистить корзину?~要永久删除回收站内容吗？~ごみ箱の中身を完全に削除しますか？~حذف محتويات سلة المحذوفات نهائيًا؟
confirmer_repair~Sichern Sie zuerst wichtige Daten. Die Prüfung kann Stunden dauern. Fortfahren?~Сначала сделайте резервную копию. Проверка может занять часы. Продолжить?~请先备份重要数据。检查可能需要数小时。继续吗？~先に大事なデータをバックアップしてください。数時間かかる場合があります。続行しますか？~انسخ بياناتك المهمة أولًا. قد يستغرق الفحص ساعات. متابعة؟
confirmer_reparation~DISM und SFC helfen bei beschädigten Systemdateien. Sie können lange dauern. Nicht unterbrechen und PC nicht ausschalten.\n\nFortfahren?~DISM и SFC нужны при повреждении системных файлов. Это долго. Не прерывайте и не выключайте компьютер.\n\nПродолжить?~DISM 和 SFC 用于修复损坏的系统文件，耗时较长。请勿中断或关机。\n\n继续吗？~DISM と SFC は破損したシステムファイルの修復用で、時間がかかります。中断や電源オフはしないでください。\n\n続行しますか？~يفيد DISM وSFC عند تلف ملفات النظام وقد يستغرقان وقتًا طويلًا. لا تقاطعهما ولا تطفئ الحاسوب.\n\nمتابعة؟
confirmer_upgrade~Abwählen, was nicht aktualisiert werden soll. Programme vorher schließen. Lizenzen werden akzeptiert.~Снимите отметки с ненужных. Закройте программы. Лицензии будут приняты.~取消勾选不需更新的软件。请先关闭它们。将接受其许可协议。~更新しないものは外してください。対象ソフトを閉じてください。ライセンスに同意します。~ألغِ تحديد ما لا تريد تحديثه. أغلق البرامج أولًا. سيتم قبول تراخيصها.
confirmer_suppr~{n} Datei(en) ({taille}) ENDGÜLTIG löschen?~БЕЗВОЗВРАТНО удалить файлы: {n} ({taille})?~要永久删除 {n} 个文件（{taille}）吗？无法撤销。~{n} 個のファイル（{taille}）を完全に削除しますか？元に戻せません。~حذف {n} ملف ({taille}) نهائيًا؟ لا يمكن التراجع.
confirmer_corbeille~{n} Datei(en) ({taille}) in den Papierkorb?~Переместить файлы в корзину: {n} ({taille})?~将 {n} 个文件（{taille}）移到回收站？~{n} 個のファイル（{taille}）をごみ箱に移動しますか？~نقل {n} ملف ({taille}) إلى سلة المحذوفات؟
par_corbeille~In den Papierkorb (wiederherstellbar)~В корзину (можно восстановить)~移到回收站（可恢复）~ごみ箱に移動（復元可能）~النقل إلى سلة المحذوفات (يمكن الاسترجاع)
avis_suppr~Größte Dateien außerhalb der Systemordner. Nur auswählen, was Sie kennen.~Крупнейшие файлы вне системных папок. Отмечайте только знакомые.~系统文件夹之外的最大文件。只勾选您认识的文件。~システムフォルダー以外の大きなファイルです。分かるものだけ選択してください。~أكبر الملفات خارج مجلدات النظام. حدد فقط ما تعرفه.
selection~Auswahl: {n} Datei(en), {taille}~Выбрано: {n}, {taille}~已选：{n} 个文件，{taille}~選択: {n} 件、{taille}~المحدد: {n} ملف، {taille}
occupe_titre~Vorgang läuft~Идёт операция~正在操作~処理中~عملية جارية
occupe~Bitte vor dem Beenden warten.~Дождитесь окончания перед выходом.~请等待完成后再退出。~終了する前にお待ちください。~يرجى الانتظار قبل الخروج.
occupe_critique~DISM oder SFC läuft. Bitte nicht unterbrechen.~Работает DISM или SFC. Не прерывайте.~DISM 或 SFC 正在运行，请勿中断。~DISM または SFC を実行中です。中断しないでください。~DISM أو SFC قيد التشغيل. لا تقاطعه.
arret_demande~Stopp angefordert: Der Schritt wird noch beendet.~Запрошена остановка: текущий шаг завершится.~已请求停止：当前步骤将先完成。~停止を要求しました。現在の手順は完了します。~طُلب الإيقاف: ستكتمل الخطوة الحالية أولًا.
deja~Die Anwendung läuft bereits.~Приложение уже запущено.~程序已在运行。~アプリはすでに起動しています。~التطبيق مفتوح بالفعل.
droits_titre~Fehlende Rechte~Недостаточно прав~权限不足~権限が不足しています~صلاحيات غير كافية
droits~Als Administrator unter Windows starten.~Запустите в Windows от имени администратора.~请在 Windows 中以管理员身份运行。~Windows で管理者として実行してください。~شغّل التطبيق على ويندوز كمسؤول.
aide_fenetre~Abwählen zum Deaktivieren, dann „Übernehmen“. ⚠️: Sicherheit oder Treiber.~Снимите отметку, затем «Применить». ⚠️: защита или драйвер.~取消勾选以禁用，然后点“应用”。⚠️：安全软件或驱动。~外すと無効になります。その後「適用」。⚠️: セキュリティまたはドライバー。~ألغِ التحديد للتعطيل ثم «تطبيق». ⚠️: برنامج حماية أو تعريف.
recap~Änderungen übernehmen? (☑ aktiv, ☐ inaktiv)~Применить изменения? (☑ вкл., ☐ выкл.)~应用这些更改？（☑ 启用，☐ 禁用）~変更を適用しますか？（☑ 有効、☐ 無効）~تطبيق التغييرات؟ (☑ مفعّل، ☐ معطّل)
confirmer_defaire~Ursprünglichen Zustand wiederherstellen?~Восстановить исходное состояние?~要恢复原始状态吗？~元の状態に戻しますか？~استعادة الحالة الأصلية؟
op_chkdsk~CHKDSK~CHKDSK~CHKDSK~CHKDSK~CHKDSK
op_dism~DISM~DISM~DISM~DISM~DISM
op_sfc~SFC~SFC~SFC~SFC~SFC
corbeille_ok~{n} Datei(en) in den Papierkorb verschoben ({taille}), {ko} fehlgeschlagen. Zum Freigeben Papierkorb leeren.~В корзину отправлено файлов: {n} ({taille}), ошибок: {ko}. Очистите корзину, чтобы освободить место.~已将 {n} 个文件移入回收站（{taille}），{ko} 个失败。清空回收站以释放空间。~{n} 個のファイルをごみ箱に移動しました（{taille}）、失敗 {ko} 件。空き容量を増やすにはごみ箱を空にしてください。~تم نقل {n} ملف إلى سلة المحذوفات ({taille})، وفشل {ko}. أفرغ السلة لتحرير المساحة.
suppr_ok~{n} Datei(en) gelöscht, {taille} freigegeben, {ko} fehlgeschlagen.~Удалено файлов: {n}, освобождено {taille}, ошибок: {ko}.~已删除 {n} 个文件，释放 {taille}，{ko} 个失败。~{n} 個のファイルを削除、{taille} を解放、失敗 {ko} 件。~تم حذف {n} ملف، وتحرير {taille}، وفشل {ko}.
si_systeme~System~Система~系统~システム~النظام
si_materiel~Hardware~Оборудование~硬件~ハードウェア~العتاد
si_reseau~Netzwerk und Sicherheit~Сеть и безопасность~网络与安全~ネットワークとセキュリティ~الشبكة والأمان
si_os~Windows~Windows~Windows~Windows~Windows
si_version~Version~Версия~版本~バージョン~الإصدار
si_installe~Installiert am~Дата установки~安装日期~インストール日~تاريخ التثبيت
si_allume~Laufzeit~Время работы~运行时间~稼働時間~مدة التشغيل
si_nom~PC-Name~Имя ПК~计算机名~PC 名~اسم الحاسوب
si_cpu~Prozessor~Процессор~处理器~プロセッサ~المعالج
si_carte~Mainboard~Материнская плата~主板~マザーボード~اللوحة الأم
si_bios~BIOS~BIOS~BIOS~BIOS~BIOS
si_memoire~RAM frei / gesamt~ОЗУ своб. / всего~内存可用 / 总计~メモリ 空き / 合計~الذاكرة المتاحة / الكلية
si_barrette~RAM-Modul~Модуль памяти~内存条~メモリモジュール~وحدة الذاكرة
si_gpu~Grafikkarte~Видеокарта~显卡~グラフィックカード~بطاقة الرسومات
si_ip~Lokale IP-Adresse~Локальный IP-адрес~本地 IP 地址~ローカル IP アドレス~عنوان IP المحلي
si_secureboot~Secure Boot~Secure Boot~安全启动~セキュアブート~الإقلاع الآمن
si_tpm~TPM bereit~TPM готов~TPM 就绪~TPM 準備完了~TPM جاهز
si_defender~Defender Echtzeitschutz~Defender в реальном времени~Defender 实时保护~Defender リアルタイム保護~حماية Defender الفورية
conseil_technologie~Alte Version deinstallieren, dann die neue installieren (Einstellungen sichern).~Удалите старую версию, затем установите новую (сохраните настройки).~请先卸载旧版本，再安装新版本（请备份设置）。~旧バージョンをアンインストールしてから新版をインストールしてください（設定はバックアップ）。~أزل الإصدار القديم ثم ثبّت الجديد (احفظ إعداداتك).
conseil_hachage~Die Datei passt nicht zur erwarteten Prüfsumme. Prüfung nicht umgehen: später erneut versuchen oder die offizielle Website nutzen.~Хеш файла не совпадает. Не обходите эту проверку: повторите позже или скачайте с официального сайта.~文件哈希值不匹配。请勿绕过此检查：稍后重试或从官网下载。~ファイルのハッシュが一致しません。このチェックは回避せず、後で再試行するか公式サイトを利用してください。~الملف لا يطابق البصمة المتوقعة. لا تتجاوز هذا الفحص: أعد المحاولة لاحقًا أو استخدم الموقع الرسمي.
conseil_183~Oft „bereits vorhanden“: zugehörige Programme schließen und erneut versuchen, sonst neu installieren.~Часто «уже существует»: закройте связанные программы и повторите, иначе переустановите.~常见原因是“已存在”：关闭相关程序后重试，否则请卸载后重装。~「既に存在する」場合が多いです。関連プログラムを閉じて再試行するか、再インストールしてください。~غالبًا «موجود مسبقًا»: أغلق البرامج المرتبطة وأعد المحاولة، وإلا فأعد التثبيت.
maj_paquet~⏳ [{i}/{n}] {nom}: {a} → {b}~⏳ [{i}/{n}] {nom}: {a} → {b}~⏳ [{i}/{n}] {nom}：{a} → {b}~⏳ [{i}/{n}] {nom}: {a} → {b}~⏳ [{i}/{n}] {nom}: {a} → {b}
maj_tronque~{nom}: ID unvollständig, bitte manuell aktualisieren~{nom}: неполный ID, обновите вручную~{nom}：ID 不完整，请手动更新~{nom}: ID が不完全です。手動で更新してください~{nom}: المعرّف غير مكتمل، حدّثه يدويًا
maj_bilan~{ok} erfolgreich, {ko} fehlgeschlagen, {r} nicht bearbeitet~Успешно: {ok}, ошибок: {ko}, не обработано: {r}~成功 {ok} 个，失败 {ko} 个，未处理 {r} 个~成功 {ok}、失敗 {ko}、未処理 {r}~نجح {ok}، فشل {ko}، لم تتم معالجة {r}
sensible~Vermutlich Sicherheitssoftware oder Treiber: Vorsicht.~Вероятно, защита или драйвер: будьте осторожны.~可能是安全软件或驱动程序：请谨慎。~セキュリティソフトかドライバーの可能性があります。注意してください。~ربما برنامج أمان أو تعريف: توخَّ الحذر.
erreurs~Liste unvollständig:~Список неполный:~列表不完整：~一覧は不完全です:~القائمة غير مكتملة:
src_approuve~Registrierung / Ordner~Реестр / папка~注册表 / 文件夹~レジストリ / フォルダー~السجل / مجلد
src_store~Microsoft Store~Microsoft Store~Microsoft Store~Microsoft Store~Microsoft Store
src_tache~Geplante Aufgabe~Задача планировщика~计划任务~スケジュールされたタスク~مهمة مجدولة
src_service~Dienst~Служба~服务~サービス~خدمة
src_lecture~Nur Anzeige~Только чтение~只读~読み取り専用~للقراءة فقط
maj_nombre~⬆ {n} Update(s) verfügbar~⬆ Доступно обновлений: {n}~⬆ 有 {n} 个可用更新~⬆ {n} 件の更新があります~⬆ التحديثات المتاحة: {n}
info~Windows: {os}\nProzessor: {cpu}\nRAM: {libre} GB frei von {total} GB\nLaufzeit: {j} T {h} Std~Windows: {os}\nПроцессор: {cpu}\nПамять: свободно {libre} из {total} ГБ\nВремя работы: {j} д {h} ч~Windows：{os}\n处理器：{cpu}\n内存：可用 {libre} GB / 共 {total} GB\n运行时间：{j} 天 {h} 小时~Windows: {os}\nプロセッサ: {cpu}\nメモリ: 空き {libre} GB / {total} GB\n稼働時間: {j} 日 {h} 時間~Windows: {os}\nالمعالج: {cpu}\nالذاكرة: {libre} من {total} GB متاحة\nمدة التشغيل: {j} يوم {h} ساعة
space_resume~Laufwerk C: analysiert (nichts gelöscht)~Диск C: проанализирован (ничего не удалено)~已分析 C: 盘（未删除任何内容）~C: ドライブを分析しました（削除はしていません）~تم فحص القرص C: (لم يُحذف شيء)
gros_dossiers~Größte Ordner:~Самые большие папки:~最大的文件夹：~大きいフォルダー:~أكبر المجلدات:
sous_dossiers~Größte Unterordner:~Самые большие подпапки:~最大的子文件夹：~大きいサブフォルダー:~أكبر المجلدات الفرعية:
gros_fichiers~Größte Dateien:~Самые большие файлы:~最大的文件：~大きいファイル:~أكبر الملفات:
maj_oui~Updates verfügbar~Доступны обновления~有可用更新~更新があります~توجد تحديثات
maj_non~Keine Updates gefunden~Обновления не найдены~未发现更新~更新はありません~لا توجد تحديثات
maj_ok~Updates abgeschlossen~Обновление завершено~更新完成~更新が完了しました~اكتملت التحديثات
aide_disks~Zustand der Datenträger. Einige Sekunden.~Состояние физических дисков. Несколько секунд.~物理磁盘健康状况。几秒钟。~物理ディスクの状態。数秒。~حالة الأقراص. بضع ثوانٍ.
aide_restore~Erstellt einen Wiederherstellungspunkt. 1-2 Min.~Создаёт точку восстановления. 1-2 мин.~创建还原点。1-2 分钟。~復元ポイントを作成。1～2 分。~ينشئ نقطة استعادة. 1-2 دقيقة.
aide_clean~Löscht temporäre Dateien, die älter als 24 Std. sind.~Удаляет временные файлы старше 24 ч.~删除超过 24 小时的临时文件。~24 時間以上前の一時ファイルを削除。~يحذف الملفات المؤقتة الأقدم من 24 ساعة.
aide_bin~Leert den Papierkorb endgültig. Einige Sekunden.~Безвозвратно очищает корзину.~永久清空回收站。几秒钟。~ごみ箱を完全に空にします。数秒。~يفرغ سلة المحذوفات نهائيًا.
aide_dns~Leert den DNS-Cache. Einige Sekunden.~Очищает кэш DNS. Несколько секунд.~刷新 DNS 缓存。几秒钟。~DNS キャッシュを消去。数秒。~يمسح ذاكرة DNS. بضع ثوانٍ.
aide_chkdsk~Prüft C: ohne Neustart. Einige Minuten.~Проверяет C: без перезагрузки. Несколько минут.~无需重启即可扫描 C:。几分钟。~再起動せずに C: をスキャン。数分。~يفحص C: دون إعادة تشغيل. بضع دقائق.
aide_dism~Prüft und repariert das Windows-Abbild. 10-30 Min.~Проверяет и восстанавливает образ Windows. 10-30 мин.~检查并修复 Windows 映像。10-30 分钟。~Windows イメージを検査・修復。10～30 分。~يفحص صورة Windows ويصلحها. 10-30 دقيقة.
aide_sfc~Prüft Systemdateien. 5-20 Min.~Проверяет системные файлы. 5-20 мин.~检查系统文件。5-20 分钟。~システムファイルを検査。5～20 分。~يفحص ملفات النظام. 5-20 دقيقة.
aide_info~Windows-Version, Prozessor, RAM. Einige Sekunden.~Версия Windows, процессор, память.~Windows 版本、处理器、内存。几秒钟。~Windows のバージョン、CPU、メモリ。数秒。~إصدار Windows والمعالج والذاكرة.
aide_space~Listet die größten Ordner und Dateien auf C:. Mehrere Minuten.~Крупнейшие папки и файлы на C:. Несколько минут.~列出 C: 上最大的文件夹和文件。数分钟。~C: の大きいフォルダーとファイルを一覧表示。数分。~يعرض أكبر المجلدات والملفات في C:. عدة دقائق.
aide_updates~Listet Updates über winget auf. Ca. 1 Min.~Список обновлений через winget. Около 1 мин.~使用 winget 列出更新。约 1 分钟。~winget で更新を一覧表示。約 1 分。~يعرض التحديثات عبر winget. نحو دقيقة.
fs_ok~✅ Keine Fehler im Dateisystem gefunden~✅ Ошибок файловой системы не найдено~✅ 未发现文件系统问题~✅ ファイルシステムに問題はありません~✅ لم يُعثر على مشكلة في نظام الملفات
fs_non~⚠️ CHKDSK meldet ein Problem (Code {code}), Bericht unten~⚠️ CHKDSK сообщает о проблеме (код {code}), отчёт ниже~⚠️ CHKDSK 报告问题（代码 {code}），报告见下~⚠️ CHKDSK が問題を報告しました（コード {code}）。下のレポートを参照~⚠️ أبلغ CHKDSK عن مشكلة (الرمز {code})، التقرير أدناه
espace~Laufwerk C: {libre} GB frei von {total} GB ({pct} %)~Диск C: свободно {libre} из {total} ГБ ({pct}%)~C: 盘：可用 {libre} GB / 共 {total} GB（{pct}%）~C: ドライブ: 空き {libre} GB / {total} GB（{pct}%）~القرص C: {libre} من {total} GB متاحة ({pct}%)
secteurs~{icone} Defekte Sektoren: {ko} KB~{icone} Повреждённые секторы: {ko} КБ~{icone} 坏扇区：{ko} KB~{icone} 不良セクター: {ko} KB~{icone} القطاعات التالفة: {ko} KB
rapport~Vollständiger Bericht im gespeicherten Protokoll.~Полный отчёт есть в сохранённом журнале.~完整报告包含在保存的日志中。~完全なレポートは保存したログに含まれます。~التقرير الكامل مضمّن في السجل المحفوظ.
erreur_fichier~Speichern nicht möglich: {e}~Не удалось сохранить: {e}~无法保存：{e}~保存できません: {e}~تعذّر الحفظ: {e}
aucune~Keine Aktion ausgeführt.~Операции не выполнялись.~未执行任何操作。~操作は実行されませんでした。~لم تُنفَّذ أي عملية.
bin_vide~Der Papierkorb ist bereits leer.~Корзина уже пуста.~回收站已为空。~ごみ箱はすでに空です。~سلة المحذوفات فارغة بالفعل.
bin_ok~Papierkorb geleert, {taille} freigegeben.~Корзина очищена, освобождено {taille}.~回收站已清空，释放 {taille}。~ごみ箱を空にし、{taille} を解放しました。~تم إفراغ السلة وتحرير {taille}.
bin_erreur~Der Papierkorb konnte nicht geleert werden.~Не удалось очистить корзину.~无法清空回收站。~ごみ箱を空にできませんでした。~تعذّر إفراغ سلة المحذوفات.
libere~Freigegebener Speicher: {taille}~Освобождено: {taille}~释放空间：{taille}~解放した容量: {taille}~المساحة المحررة: {taille}
disque~{icone} {nom}  •  {type}, {go} GB  •  {etat}~{icone} {nom}  •  {type}, {go} ГБ  •  {etat}~{icone} {nom}  •  {type}，{go} GB  •  {etat}~{icone} {nom}  •  {type}、{go} GB  •  {etat}~{icone} {nom}  •  {type}، {go} GB  •  {etat}
disques_ok~{n} Datenträger in gutem Zustand~Исправных дисков: {n}~{n} 个磁盘状态良好~{n} 台のディスクは正常です~الأقراص السليمة: {n}
disques_alerte~{n} Datenträger prüfen~Дисков, требующих внимания: {n}~{n} 个磁盘需要注意~{n} 台のディスクに注意が必要です~أقراص تحتاج إلى انتباه: {n}
Healthy~Fehlerfrei~Исправен~良好~正常~سليم
Warning~Warnung~Предупреждение~警告~警告~تحذير
Unhealthy~Fehlerhaft~Неисправен~故障~異常~تالف
Unknown~Unbekannt~Неизвестно~未知~不明~غير معروف
disque_alerte~Sichern Sie jetzt Ihre Daten.~Срочно сделайте резервную копию.~请立即备份数据。~今すぐデータをバックアップしてください。~انسخ بياناتك احتياطيًا الآن.
disque_inconnu~Datenträgerzustand nicht lesbar.~Не удалось прочитать состояние дисков.~无法读取磁盘状态。~ディスクの状態を読み取れません。~تعذّرت قراءة حالة الأقراص.
repair_ok~chkdsk geplant. Starten Sie den PC neu.~chkdsk запланирован. Перезагрузите компьютер.~已计划 chkdsk。请重启计算机。~chkdsk を予約しました。再起動してください。~تمت جدولة chkdsk. أعد تشغيل الحاسوب.
repair_non~Planung nicht bestätigt. In einem Administrator-Terminal: chkdsk C: /f /r~Планирование не подтверждено. В терминале администратора: chkdsk C: /f /r~未确认计划。请在管理员终端运行：chkdsk C: /f /r~予約を確認できません。管理者ターミナルで実行: chkdsk C: /f /r~لم يتم تأكيد الجدولة. في طرفية المسؤول: chkdsk C: /f /r
commande~Befehl: {c}~Команда: {c}~命令：{c}~コマンド: {c}~الأمر: {c}
nettoyage~Bereinige {d}~Очистка {d}~正在清理 {d}~{d} をクリーンアップ中~تنظيف {d}
aucun_dossier~Kein temporärer Ordner gefunden.~Временные папки не найдены.~未找到临时文件夹。~一時フォルダーが見つかりません。~لم يُعثر على مجلد مؤقت.
supprimes~Gelöschte Dateien: {s} (gesperrt oder nicht zugänglich: {i})~Удалено файлов: {s} (заняты или недоступны: {i})~已删除文件：{s}（占用或无法访问：{i}）~削除したファイル: {s}（使用中またはアクセス不可: {i}）~الملفات المحذوفة: {s} (مقفلة أو غير متاحة: {i})
termine~{nom} beendet (Code {code})~{nom} завершено (код {code})~{nom} 已完成（代码 {code}）~{nom} が完了しました（コード {code}）~انتهى {nom} (الرمز {code})
echec~{nom} fehlgeschlagen (Code {code})~{nom}: ошибка (код {code})~{nom} 失败（代码 {code}）~{nom} が失敗しました（コード {code}）~فشل {nom} (الرمز {code})
redemarrage~Neustart erforderlich.~Требуется перезагрузка.~需要重启。~再起動が必要です。~يلزم إعادة التشغيل.
point_ok~Anforderung des Wiederherstellungspunkts abgeschlossen.~Запрос на точку восстановления выполнен.~还原点请求已完成。~復元ポイントの要求が完了しました。~اكتمل طلب نقطة الاستعادة.
point_non~Wiederherstellungspunkt nicht erstellt (Code {code})~Точка восстановления не создана (код {code})~未创建还原点（代码 {code}）~復元ポイントは作成されませんでした（コード {code}）~لم تُنشأ نقطة الاستعادة (الرمز {code})
"""
AUTRES = {code: {} for code in CODES}
for ligne in TABLE.strip().splitlines():
    cle, *textes = ligne.split("~")
    for code, texte in zip(CODES, textes):
        AUTRES[code][cle] = texte.replace("\\n", "\n")

# espagnol, portugais (Brésil), italien, polonais, coréen
CODES_2 = ("es", "pt", "it", "pl", "ko")
TABLE_2 = r"""
op_disks~Estado de los discos~Integridade dos discos~Stato dei dischi~Stan dysków~디스크 상태
op_restore~Punto de restauración~Ponto de restauração~Punto di ripristino~Punkt przywracania~복원 지점
op_clean~Limpiar temporales~Limpar temporários~Pulizia file temporanei~Czyszczenie plików tymczasowych~임시 파일 정리
op_bin~Vaciar la papelera~Esvaziar a lixeira~Svuota cestino~Opróżnij kosz~휴지통 비우기
op_dns~Vaciar caché DNS~Limpar cache DNS~Svuota cache DNS~Wyczyść pamięć DNS~DNS 캐시 비우기
op_info~Información del sistema~Informações do sistema~Informazioni di sistema~Informacje o systemie~시스템 정보
op_space~Espacio en disco~Espaço em disco~Spazio su disco~Miejsce na dysku~디스크 공간
op_updates~Buscar actualizaciones~Verificar atualizações~Cerca aggiornamenti~Sprawdź aktualizacje~업데이트 확인
op_startup~Programas de inicio~Programas de inicialização~Programmi di avvio~Programy startowe~시작 프로그램
op_repair~🛠 Programar chkdsk /f /r al reiniciar~🛠 Agendar chkdsk /f /r na reinicialização~🛠 Pianifica chkdsk /f /r al riavvio~🛠 Zaplanuj chkdsk /f /r po restarcie~🛠 재시작 시 chkdsk /f /r 예약
op_upgrade~⬆ Elegir y actualizar…~⬆ Escolher e atualizar…~⬆ Scegli e aggiorna…~⬆ Wybierz i zaktualizuj…~⬆ 선택하여 업데이트…
op_delete~🗑 Elegir archivos para eliminar…~🗑 Escolher arquivos para excluir…~🗑 Scegli file da eliminare…~🗑 Wybierz pliki do usunięcia…~🗑 삭제할 파일 선택…
op_chkdsk~CHKDSK~CHKDSK~CHKDSK~CHKDSK~CHKDSK
op_dism~DISM~DISM~DISM~DISM~DISM
op_sfc~SFC~SFC~SFC~SFC~SFC
titre_upgrade~Actualizaciones~Atualizações~Aggiornamenti~Aktualizacje~업데이트
complet~🚀 Mantenimiento completo~🚀 Manutenção completa~🚀 Manutenzione completa~🚀 Pełna konserwacja~🚀 전체 유지 관리
arret~⏹ Detener tras el paso actual~⏹ Parar após a etapa atual~⏹ Ferma dopo il passaggio attuale~⏹ Zatrzymaj po bieżącym kroku~⏹ 현재 단계 후 중지
pret~Listo~Pronto~Pronto~Gotowe~준비됨
en_cours~En curso: {nom}~Em andamento: {nom}~In corso: {nom}~W toku: {nom}~실행 중: {nom}
arret_demande~Parada solicitada: el paso actual terminará antes.~Parada solicitada: a etapa atual vai terminar.~Arresto richiesto: il passaggio attuale verrà completato.~Zażądano zatrzymania: bieżący krok zostanie dokończony.~중지 요청됨: 현재 단계는 끝까지 진행됩니다.
bilan~Resumen~Resumo~Riepilogo~Podsumowanie~요약
aucune~No se ejecutó ninguna operación.~Nenhuma operação executada.~Nessuna operazione eseguita.~Nie wykonano żadnej operacji.~실행된 작업이 없습니다.
occupe_titre~Operación en curso~Operação em andamento~Operazione in corso~Operacja w toku~작업 진행 중
occupe~Espere antes de salir.~Aguarde antes de sair.~Attendi prima di uscire.~Poczekaj przed zamknięciem.~종료하기 전에 기다려 주세요.
occupe_critique~DISM o SFC en ejecución. Interrumpirlo es arriesgado: espere a que termine.~DISM ou SFC em execução. Interromper é arriscado: aguarde o término.~DISM o SFC in esecuzione. Interromperlo è rischioso: attendi la fine.~Trwa DISM lub SFC. Przerwanie jest ryzykowne: poczekaj na zakończenie.~DISM 또는 SFC 실행 중입니다. 중단하면 위험하니 끝날 때까지 기다리세요.
droits_titre~Permisos insuficientes~Permissões insuficientes~Permessi insufficienti~Niewystarczające uprawnienia~권한 부족
droits~Ejecute la aplicación en Windows como administrador.~Execute o aplicativo no Windows como administrador.~Esegui l'applicazione in Windows come amministratore.~Uruchom aplikację w Windows jako administrator.~Windows에서 관리자 권한으로 실행하세요.
reglages~Ajustes~Configurações~Impostazioni~Ustawienia~설정
langue~Idioma~Idioma~Lingua~Język~언어
theme~Tema~Tema~Tema~Motyw~테마
clair~Claro~Claro~Chiaro~Jasny~밝게
sombre~Oscuro~Escuro~Scuro~Ciemny~어둡게
notifications~Notificaciones~Notificações~Notifiche~Powiadomienia~알림
etapes~Pasos del mantenimiento completo~Etapas da manutenção completa~Passaggi della manutenzione completa~Kroki pełnej konserwacji~전체 유지 관리 단계
deja~La aplicación ya está abierta.~O aplicativo já está aberto.~L'applicazione è già aperta.~Aplikacja jest już uruchomiona.~프로그램이 이미 실행 중입니다.
grp_nettoyage~Limpieza~Limpeza~Pulizia~Czyszczenie~정리
grp_reparation~Verificación y reparación~Verificação e reparo~Verifica e riparazione~Sprawdzanie i naprawa~검사 및 복구
grp_outils~Herramientas~Ferramentas~Strumenti~Narzędzia~도구
journal~Registro~Registro~Registro~Dziennik~로그
enregistrer~💾 Guardar registro~💾 Salvar registro~💾 Salva registro~💾 Zapisz dziennik~💾 로그 저장
erreur_fichier~No se pudo guardar: {e}~Não foi possível salvar: {e}~Impossibile salvare: {e}~Nie można zapisać: {e}~저장할 수 없습니다: {e}
confirmer_bin~¿Eliminar definitivamente el contenido de la papelera?~Excluir definitivamente o conteúdo da lixeira?~Eliminare definitivamente il contenuto del cestino?~Trwale usunąć zawartość kosza?~휴지통 내용을 영구 삭제할까요?
confirmer_repair~Haga antes una copia de sus datos importantes. La comprobación al reiniciar puede durar horas. ¿Continuar?~Faça antes um backup dos dados importantes. A verificação na reinicialização pode levar horas. Continuar?~Esegui prima un backup dei dati importanti. La verifica al riavvio può durare ore. Continuare?~Najpierw wykonaj kopię ważnych danych. Sprawdzanie po restarcie może trwać kilka godzin. Kontynuować?~먼저 중요한 데이터를 백업하세요. 재시작 시 검사는 몇 시간이 걸릴 수 있습니다. 계속할까요?
confirmer_reparation~DISM y SFC sirven sobre todo ante archivos de Windows dañados o errores extraños.\n\nPueden tardar 30 minutos o más. No los interrumpa: no cierre la aplicación ni apague el equipo.\n\n¿Continuar?~DISM e SFC são úteis principalmente para arquivos do Windows corrompidos ou erros estranhos.\n\nPodem levar 30 minutos ou mais. Não os interrompa: não feche o aplicativo nem desligue o computador.\n\nContinuar?~DISM e SFC servono soprattutto in caso di file di Windows danneggiati o errori strani.\n\nPossono richiedere 30 minuti o più. Non interromperli: non chiudere l'applicazione né spegnere il computer.\n\nContinuare?~DISM i SFC przydają się głównie przy uszkodzonych plikach Windows lub dziwnych błędach.\n\nMogą trwać 30 minut lub dłużej. Nie przerywaj ich: nie zamykaj aplikacji i nie wyłączaj komputera.\n\nKontynuować?~DISM과 SFC는 주로 Windows 파일 손상이나 이상한 오류에 유용합니다.\n\n30분 이상 걸릴 수 있습니다. 중단하지 마세요: 프로그램을 닫거나 컴퓨터를 끄지 마세요.\n\n계속할까요?
tout_cocher~Marcar todo~Marcar tudo~Seleziona tutto~Zaznacz wszystko~모두 선택
tout_decocher~Desmarcar todo~Desmarcar tudo~Deseleziona tutto~Odznacz wszystko~모두 해제
mettre_a_jour~Actualizar~Atualizar~Aggiorna~Zaktualizuj~업데이트
annuler~Cancelar~Cancelar~Annulla~Anuluj~취소
confirmer_upgrade~Desmarque lo que no quiera actualizar; la elección se recuerda. Cierre los programas marcados. Se aceptarán sus licencias.~Desmarque o que não quiser atualizar; a escolha é lembrada. Feche os programas marcados. As licenças serão aceitas.~Deseleziona ciò che non vuoi aggiornare; la scelta viene ricordata. Chiudi i programmi selezionati. Le licenze saranno accettate.~Odznacz programy, których nie chcesz aktualizować; wybór zostanie zapamiętany. Zamknij zaznaczone programy. Ich licencje zostaną zaakceptowane.~업데이트하지 않을 항목은 해제하세요. 선택은 저장됩니다. 선택한 프로그램은 닫아 주세요. 라이선스에 동의한 것으로 처리됩니다.
maj_paquet~⏳ [{i}/{n}] {nom}: {a} → {b}~⏳ [{i}/{n}] {nom}: {a} → {b}~⏳ [{i}/{n}] {nom}: {a} → {b}~⏳ [{i}/{n}] {nom}: {a} → {b}~⏳ [{i}/{n}] {nom}: {a} → {b}
maj_tronque~{nom}: identificador incompleto, actualice a mano~{nom}: ID incompleto, atualize manualmente~{nom}: ID incompleto, aggiorna manualmente~{nom}: niepełny identyfikator, zaktualizuj ręcznie~{nom}: ID가 잘렸습니다. 직접 업데이트하세요
maj_bilan~{ok} correctas, {ko} fallidas, {r} sin procesar~{ok} com sucesso, {ko} com falha, {r} não processadas~{ok} riuscite, {ko} fallite, {r} non elaborate~Udane: {ok}, nieudane: {ko}, pominięte: {r}~성공 {ok}, 실패 {ko}, 미처리 {r}
maj_nombre~⬆ {n} actualización(es) disponible(s)~⬆ {n} atualização(ões) disponível(is)~⬆ {n} aggiornamento/i disponibile/i~⬆ Dostępne aktualizacje: {n}~⬆ 업데이트 {n}개 가능
maj_oui~Actualizaciones disponibles~Atualizações disponíveis~Aggiornamenti disponibili~Dostępne aktualizacje~업데이트 가능
maj_non~No se encontraron actualizaciones~Nenhuma atualização encontrada~Nessun aggiornamento trovato~Nie znaleziono aktualizacji~업데이트가 없습니다
maj_ok~Actualizaciones terminadas~Atualizações concluídas~Aggiornamenti completati~Aktualizacje zakończone~업데이트 완료
conseil_technologie~Desinstale la versión antigua e instale la nueva (guarde sus ajustes).~Desinstale a versão antiga e instale a nova (salve suas configurações).~Disinstalla la vecchia versione, poi installa la nuova (salva le impostazioni).~Odinstaluj starą wersję, potem zainstaluj nową (zapisz ustawienia).~이전 버전을 제거한 뒤 새 버전을 설치하세요(설정 백업).
conseil_hachage~El archivo no coincide con la huella esperada. No omita este control: reintente más tarde o use el sitio oficial.~O arquivo não corresponde ao hash esperado. Não ignore essa verificação: tente depois ou use o site oficial.~Il file non corrisponde all'hash previsto. Non aggirare il controllo: riprova più tardi o usa il sito ufficiale.~Plik nie zgadza się z oczekiwaną sumą kontrolną. Nie omijaj tej kontroli: spróbuj później lub użyj oficjalnej strony.~파일이 예상 해시와 다릅니다. 이 검사를 우회하지 말고 나중에 다시 시도하거나 공식 사이트를 이용하세요.
conseil_183~A menudo significa «ya existe»: cierre los programas relacionados y reintente, o reinstale.~Muitas vezes significa “já existe”: feche os programas relacionados e tente de novo, ou reinstale.~Spesso significa «esiste già»: chiudi i programmi collegati e riprova, oppure reinstalla.~Często oznacza „już istnieje”: zamknij powiązane programy i spróbuj ponownie albo zainstaluj od nowa.~흔히 "이미 존재함"을 뜻합니다. 관련 프로그램을 닫고 다시 시도하거나 재설치하세요.
avis_suppr~Los archivos más grandes fuera de las carpetas del sistema (máx. 100). Marque solo lo que reconozca: puede ser un documento, una máquina virtual o datos de un programa.~Os maiores arquivos fora das pastas do sistema (máx. 100). Marque apenas o que reconhecer: pode ser um documento, uma máquina virtual ou dados de um programa.~I file più grandi fuori dalle cartelle di sistema (max 100). Seleziona solo ciò che riconosci: può essere un documento, una macchina virtuale o dati di un programma.~Największe pliki poza folderami systemowymi (maks. 100). Zaznaczaj tylko to, co rozpoznajesz: to może być dokument, maszyna wirtualna lub dane programu.~시스템 폴더 외의 가장 큰 파일입니다(최대 100개). 확실히 아는 파일만 선택하세요. 문서, 가상 머신 또는 프로그램 데이터일 수 있습니다.
par_corbeille~Enviar a la papelera (recuperable; vacíela para liberar espacio)~Enviar para a lixeira (recuperável; esvazie para liberar espaço)~Sposta nel cestino (recuperabile; svuotalo per liberare spazio)~Przenieś do kosza (można odzyskać; opróżnij, aby zwolnić miejsce)~휴지통으로 보내기(복구 가능, 공간 확보는 휴지통 비우기)
supprimer~Eliminar…~Excluir…~Elimina…~Usuń…~삭제…
selection~Selección: {n} archivo(s), {taille}~Seleção: {n} arquivo(s), {taille}~Selezione: {n} file, {taille}~Zaznaczone pliki: {n}, {taille}~선택: 파일 {n}개, {taille}
confirmer_corbeille~¿Enviar {n} archivo(s) ({taille}) a la papelera?~Enviar {n} arquivo(s) ({taille}) para a lixeira?~Spostare {n} file ({taille}) nel cestino?~Przenieść pliki ({n}, {taille}) do kosza?~파일 {n}개({taille})를 휴지통으로 보낼까요?
confirmer_suppr~¿Eliminar DEFINITIVAMENTE {n} archivo(s) ({taille})? No se puede deshacer.~Excluir PERMANENTEMENTE {n} arquivo(s) ({taille})? Não pode ser desfeito.~Eliminare DEFINITIVAMENTE {n} file ({taille})? Operazione irreversibile.~TRWALE usunąć pliki ({n}, {taille})? Nie można tego cofnąć.~파일 {n}개({taille})를 영구 삭제할까요? 되돌릴 수 없습니다.
corbeille_ok~{n} archivo(s) enviado(s) a la papelera ({taille}), {ko} fallo(s). Vacíela para liberar espacio.~{n} arquivo(s) enviado(s) para a lixeira ({taille}), {ko} falha(s). Esvazie-a para liberar espaço.~{n} file spostati nel cestino ({taille}), {ko} errori. Svuota il cestino per liberare spazio.~Przeniesiono do kosza: {n} ({taille}), błędy: {ko}. Opróżnij kosz, aby zwolnić miejsce.~파일 {n}개를 휴지통으로 이동({taille}), 실패 {ko}개. 공간을 확보하려면 휴지통을 비우세요.
suppr_ok~{n} archivo(s) eliminado(s), {taille} liberados, {ko} fallo(s).~{n} arquivo(s) excluído(s), {taille} liberados, {ko} falha(s).~{n} file eliminati, {taille} liberati, {ko} errori.~Usunięto pliki: {n}, zwolniono {taille}, błędy: {ko}.~파일 {n}개 삭제, {taille} 확보, 실패 {ko}개.
si_systeme~Sistema~Sistema~Sistema~System~시스템
si_materiel~Hardware~Hardware~Hardware~Sprzęt~하드웨어
si_reseau~Red y seguridad~Rede e segurança~Rete e sicurezza~Sieć i zabezpieczenia~네트워크 및 보안
si_os~Windows~Windows~Windows~Windows~Windows
si_version~Versión~Versão~Versione~Wersja~버전
si_installe~Instalado el~Instalado em~Installato il~Data instalacji~설치 날짜
si_allume~Encendido desde hace~Ligado há~Acceso da~Czas działania~가동 시간
si_nom~Nombre del PC~Nome do PC~Nome del PC~Nazwa komputera~PC 이름
si_cpu~Procesador~Processador~Processore~Procesor~프로세서
si_carte~Placa base~Placa-mãe~Scheda madre~Płyta główna~메인보드
si_bios~BIOS~BIOS~BIOS~BIOS~BIOS
si_memoire~RAM libre / total~RAM livre / total~RAM libera / totale~RAM wolna / całość~여유 / 전체 메모리
si_barrette~Módulo de RAM~Módulo de RAM~Modulo RAM~Moduł RAM~메모리 모듈
si_gpu~Tarjeta gráfica~Placa de vídeo~Scheda video~Karta graficzna~그래픽 카드
si_ip~Dirección IP local~Endereço IP local~Indirizzo IP locale~Lokalny adres IP~로컬 IP 주소
si_secureboot~Secure Boot~Secure Boot~Secure Boot~Secure Boot~보안 부팅
si_tpm~TPM listo~TPM pronto~TPM pronto~TPM gotowy~TPM 준비
si_defender~Defender en tiempo real~Defender em tempo real~Defender in tempo reale~Ochrona Defender~Defender 실시간 보호
oui~Sí~Sim~Sì~Tak~예
non~No~Não~No~Nie~아니요
masquer_ms~Ocultar elementos de Microsoft~Ocultar itens da Microsoft~Nascondi elementi Microsoft~Ukryj elementy Microsoft~Microsoft 항목 숨기기
colonnes~Nombre|Editor|Origen|Comando~Nome|Fornecedor|Origem|Comando~Nome|Editore|Origine|Comando~Nazwa|Wydawca|Źródło|Polecenie~이름|게시자|출처|실행 파일
appliquer~Aplicar~Aplicar~Applica~Zastosuj~적용
defaire~Deshacer mis cambios~Desfazer minhas alterações~Annulla le mie modifiche~Cofnij moje zmiany~내 변경 되돌리기
actualiser~Actualizar~Atualizar~Aggiorna~Odśwież~새로 고침
fermer~Cerrar~Fechar~Chiudi~Zamknij~닫기
recherche~Buscando…~Pesquisando…~Ricerca in corso…~Wyszukiwanie…~검색 중…
aide_fenetre~Desmarque para desactivar y pulse «Aplicar». ⚠️: probable seguridad o controlador.~Desmarque para desativar e clique em “Aplicar”. ⚠️: provável segurança ou driver.~Deseleziona per disattivare, poi «Applica». ⚠️: probabile sicurezza o driver.~Odznacz, aby wyłączyć, potem „Zastosuj”. ⚠️: prawdopodobnie zabezpieczenia lub sterownik.~해제하면 비활성화됩니다. 그런 다음 "적용"을 누르세요. ⚠️: 보안 또는 드라이버로 추정.
sensible~Probable software de seguridad o controlador: precaución.~Provável software de segurança ou driver: cuidado.~Probabile software di sicurezza o driver: attenzione.~Prawdopodobnie zabezpieczenia lub sterownik: ostrożnie.~보안 소프트웨어나 드라이버일 수 있으니 주의하세요.
erreurs~Lista incompleta:~Lista incompleta:~Elenco incompleto:~Lista niekompletna:~목록이 불완전합니다:
recap~¿Aplicar estos cambios? (☑ activado, ☐ desactivado)~Aplicar estas alterações? (☑ ativado, ☐ desativado)~Applicare le modifiche? (☑ attivo, ☐ disattivato)~Zastosować zmiany? (☑ włączone, ☐ wyłączone)~변경 사항을 적용할까요? (☑ 사용, ☐ 사용 안 함)
confirmer_defaire~¿Restaurar el estado original de todo lo que cambió aquí?~Restaurar o estado original de tudo que você alterou aqui?~Ripristinare lo stato originale di tutto ciò che hai modificato qui?~Przywrócić stan pierwotny wszystkich zmian?~여기서 변경한 모든 항목을 원래대로 복원할까요?
fait~Hecho. Reinicie para comprobarlo.~Concluído. Reinicie para verificar.~Fatto. Riavvia per verificare.~Gotowe. Uruchom ponownie, aby sprawdzić.~완료. 재시작하여 확인하세요.
src_approuve~Registro / carpeta~Registro / pasta~Registro / cartella~Rejestr / folder~레지스트리 / 폴더
src_store~Microsoft Store~Microsoft Store~Microsoft Store~Microsoft Store~Microsoft Store
src_tache~Tarea programada~Tarefa agendada~Attività pianificata~Zaplanowane zadanie~예약 작업
src_service~Servicio~Serviço~Servizio~Usługa~서비스
src_lecture~Solo lectura~Somente leitura~Sola lettura~Tylko do odczytu~읽기 전용
info~Windows: {os}\nProcesador: {cpu}\nMemoria: {libre} GB libres de {total} GB\nEncendido: {j} d {h} h~Windows: {os}\nProcessador: {cpu}\nMemória: {libre} GB livres de {total} GB\nLigado há: {j} d {h} h~Windows: {os}\nProcessore: {cpu}\nMemoria: {libre} GB liberi su {total} GB\nAcceso da: {j} g {h} h~Windows: {os}\nProcesor: {cpu}\nPamięć: {libre} GB wolne z {total} GB\nCzas działania: {j} d {h} h~Windows: {os}\n프로세서: {cpu}\n메모리: {total} GB 중 {libre} GB 사용 가능\n가동 시간: {j}일 {h}시간
space_resume~Unidad C: analizada (no se borró nada)~Unidade C: analisada (nada foi excluído)~Unità C: analizzata (nulla è stato eliminato)~Przeskanowano dysk C: (nic nie usunięto)~C: 드라이브 분석 완료(삭제 없음)
gros_dossiers~Carpetas más grandes:~Maiores pastas:~Cartelle più grandi:~Największe foldery:~가장 큰 폴더:
sous_dossiers~Subcarpetas más grandes:~Maiores subpastas:~Sottocartelle più grandi:~Największe podfoldery:~가장 큰 하위 폴더:
gros_fichiers~Archivos más grandes:~Maiores arquivos:~File più grandi:~Największe pliki:~가장 큰 파일:
aide_disks~Estado de los discos físicos. Unos segundos.~Integridade dos discos físicos. Alguns segundos.~Stato dei dischi fisici. Pochi secondi.~Stan dysków fizycznych. Kilka sekund.~물리 디스크 상태. 몇 초.
aide_restore~Crea un punto de restauración. 1-2 min.~Cria um ponto de restauração. 1-2 min.~Crea un punto di ripristino. 1-2 min.~Tworzy punkt przywracania. 1-2 min.~복원 지점 생성. 1~2분.
aide_clean~Borra temporales de más de 24 h. Unos minutos.~Exclui temporários com mais de 24 h. Alguns minutos.~Elimina i temporanei più vecchi di 24 h. Pochi minuti.~Usuwa pliki tymczasowe starsze niż 24 h. Kilka minut.~24시간 지난 임시 파일 삭제. 몇 분.
aide_bin~Vacía la papelera definitivamente. Unos segundos.~Esvazia a lixeira definitivamente. Alguns segundos.~Svuota definitivamente il cestino. Pochi secondi.~Trwale opróżnia kosz. Kilka sekund.~휴지통을 영구히 비움. 몇 초.
aide_dns~Vacía la caché DNS. Unos segundos.~Limpa o cache DNS. Alguns segundos.~Svuota la cache DNS. Pochi secondi.~Czyści pamięć DNS. Kilka sekund.~DNS 캐시 비우기. 몇 초.
aide_chkdsk~Analiza C: sin reiniciar. Unos minutos.~Verifica C: sem reiniciar. Alguns minutos.~Analizza C: senza riavviare. Pochi minuti.~Skanuje C: bez restartu. Kilka minut.~재시작 없이 C: 검사. 몇 분.
aide_dism~Comprueba y repara la imagen de Windows. 10-30 min.~Verifica e repara a imagem do Windows. 10-30 min.~Controlla e ripara l'immagine di Windows. 10-30 min.~Sprawdza i naprawia obraz Windows. 10-30 min.~Windows 이미지 검사 및 복구. 10~30분.
aide_sfc~Comprueba los archivos del sistema. 5-20 min.~Verifica os arquivos do sistema. 5-20 min.~Controlla i file di sistema. 5-20 min.~Sprawdza pliki systemowe. 5-20 min.~시스템 파일 검사. 5~20분.
aide_info~Versión de Windows, procesador, memoria.~Versão do Windows, processador, memória.~Versione di Windows, processore, memoria.~Wersja Windows, procesor, pamięć.~Windows 버전, 프로세서, 메모리.
aide_space~Lista las carpetas y archivos más grandes de C:. Varios minutos.~Lista as maiores pastas e arquivos de C:. Vários minutos.~Elenca cartelle e file più grandi di C:. Diversi minuti.~Lista największych folderów i plików na C:. Kilka minut.~C:의 큰 폴더와 파일 표시. 몇 분 이상.
aide_updates~Lista actualizaciones con winget. Aprox. 1 min.~Lista atualizações com o winget. Cerca de 1 min.~Elenca gli aggiornamenti con winget. Circa 1 min.~Lista aktualizacji przez winget. Ok. 1 min.~winget으로 업데이트 확인. 약 1분.
fs_ok~✅ No se detectaron problemas en el sistema de archivos~✅ Nenhum problema no sistema de arquivos~✅ Nessun problema nel file system~✅ Nie wykryto problemów w systemie plików~✅ 파일 시스템 문제 없음
fs_non~⚠️ CHKDSK indica un problema (código {code}), informe abajo~⚠️ CHKDSK relata um problema (código {code}), relatório abaixo~⚠️ CHKDSK segnala un problema (codice {code}), rapporto sotto~⚠️ CHKDSK zgłasza problem (kod {code}), raport poniżej~⚠️ CHKDSK가 문제를 보고함(코드 {code}), 아래 보고서 참조
espace~Unidad C: {libre} GB libres de {total} GB ({pct} %)~Unidade C: {libre} GB livres de {total} GB ({pct}%)~Unità C: {libre} GB liberi su {total} GB ({pct}%)~Dysk C: {libre} GB wolne z {total} GB ({pct}%)~C: 드라이브: {total} GB 중 {libre} GB 남음({pct}%)
secteurs~{icone} Sectores defectuosos: {ko} KB~{icone} Setores defeituosos: {ko} KB~{icone} Settori danneggiati: {ko} KB~{icone} Uszkodzone sektory: {ko} KB~{icone} 불량 섹터: {ko} KB
rapport~Informe completo incluido en el registro guardado.~Relatório completo incluído no registro salvo.~Rapporto completo incluso nel registro salvato.~Pełny raport jest w zapisanym dzienniku.~전체 보고서는 저장한 로그에 포함됩니다.
bin_vide~La papelera ya está vacía.~A lixeira já está vazia.~Il cestino è già vuoto.~Kosz jest już pusty.~휴지통이 이미 비어 있습니다.
bin_ok~Papelera vaciada, {taille} liberados.~Lixeira esvaziada, {taille} liberados.~Cestino svuotato, {taille} liberati.~Kosz opróżniony, zwolniono {taille}.~휴지통을 비워 {taille}를 확보했습니다.
bin_erreur~No se pudo vaciar la papelera.~Não foi possível esvaziar a lixeira.~Impossibile svuotare il cestino.~Nie udało się opróżnić kosza.~휴지통을 비울 수 없습니다.
libere~Espacio liberado: {taille}~Espaço liberado: {taille}~Spazio liberato: {taille}~Zwolnione miejsce: {taille}~확보한 공간: {taille}
disque~{icone} {nom}  •  {type}, {go} GB  •  {etat}~{icone} {nom}  •  {type}, {go} GB  •  {etat}~{icone} {nom}  •  {type}, {go} GB  •  {etat}~{icone} {nom}  •  {type}, {go} GB  •  {etat}~{icone} {nom}  •  {type}, {go} GB  •  {etat}
disques_ok~{n} disco(s) en buen estado~{n} disco(s) em bom estado~{n} disco/i in buono stato~Sprawne dyski: {n}~정상 디스크 {n}개
disques_alerte~{n} disco(s) requieren atención~{n} disco(s) exigem atenção~{n} disco/i da controllare~Dyski wymagające uwagi: {n}~주의가 필요한 디스크 {n}개
Healthy~Buen estado~Íntegro~Integro~Sprawny~정상
Warning~Advertencia~Aviso~Avviso~Ostrzeżenie~경고
Unhealthy~Defectuoso~Com defeito~Guasto~Uszkodzony~비정상
Unknown~Desconocido~Desconhecido~Sconosciuto~Nieznany~알 수 없음
disque_alerte~Haga ya una copia de sus datos.~Faça backup dos seus dados agora.~Esegui subito un backup dei dati.~Natychmiast wykonaj kopię danych.~지금 데이터를 백업하세요.
disque_inconnu~No se pudo leer el estado de los discos.~Não foi possível ler o estado dos discos.~Impossibile leggere lo stato dei dischi.~Nie można odczytać stanu dysków.~디스크 상태를 읽을 수 없습니다.
repair_ok~chkdsk programado. Reinicie el equipo.~chkdsk agendado. Reinicie o computador.~chkdsk pianificato. Riavvia il computer.~Zaplanowano chkdsk. Uruchom komputer ponownie.~chkdsk가 예약되었습니다. 컴퓨터를 다시 시작하세요.
repair_non~Programación no confirmada. En una terminal de administrador: chkdsk C: /f /r~Agendamento não confirmado. Em um terminal de administrador: chkdsk C: /f /r~Pianificazione non confermata. In un terminale amministratore: chkdsk C: /f /r~Nie potwierdzono. W terminalu administratora: chkdsk C: /f /r~예약이 확인되지 않았습니다. 관리자 터미널에서: chkdsk C: /f /r
commande~Comando: {c}~Comando: {c}~Comando: {c}~Polecenie: {c}~명령: {c}
nettoyage~Limpiando {d}~Limpando {d}~Pulizia di {d}~Czyszczenie {d}~{d} 정리 중
aucun_dossier~No se encontró ninguna carpeta temporal.~Nenhuma pasta temporária encontrada.~Nessuna cartella temporanea trovata.~Nie znaleziono folderu tymczasowego.~임시 폴더를 찾을 수 없습니다.
supprimes~Archivos eliminados: {s} (bloqueados o inaccesibles: {i})~Arquivos excluídos: {s} (bloqueados ou inacessíveis: {i})~File eliminati: {s} (bloccati o inaccessibili: {i})~Usunięte pliki: {s} (zablokowane lub niedostępne: {i})~삭제한 파일: {s} (잠김 또는 접근 불가: {i})
termine~{nom} terminado (código {code})~{nom} concluído (código {code})~{nom} completato (codice {code})~{nom} zakończono (kod {code})~{nom} 완료(코드 {code})
echec~{nom} falló (código {code})~{nom} falhou (código {code})~{nom} non riuscito (codice {code})~{nom} nie powiodło się (kod {code})~{nom} 실패(코드 {code})
redemarrage~Se requiere reiniciar.~É necessário reiniciar.~Riavvio necessario.~Wymagane ponowne uruchomienie.~다시 시작해야 합니다.
point_ok~Solicitud de punto de restauración completada.~Solicitação de ponto de restauração concluída.~Richiesta del punto di ripristino completata.~Żądanie punktu przywracania zakończone.~복원 지점 요청이 완료되었습니다.
point_non~No se creó el punto de restauración (código {code})~Ponto de restauração não criado (código {code})~Punto di ripristino non creato (codice {code})~Nie utworzono punktu przywracania (kod {code})~복원 지점을 만들지 못했습니다(코드 {code})
"""
for ligne in TABLE_2.strip().splitlines():
    cle, *textes = ligne.split("~")
    for code, texte in zip(CODES_2, textes):
        AUTRES.setdefault(code, {})[cle] = texte.replace("\\n", "\n")

# noms des thèmes de couleurs
for code, nom in zip(('de', 'ru', 'zh', 'ja', 'ar', 'es', 'pt', 'it', 'pl', 'ko'), ('Messing', 'Латунь', '黄铜', '真鍮', 'نحاسي', 'Latón', 'Latão', 'Ottone', 'Mosiądz', '황동')):
    AUTRES[code]['laiton'] = nom
for code, nom in zip(('de', 'ru', 'zh', 'ja', 'ar', 'es', 'pt', 'it', 'pl', 'ko'), ('Phosphor', 'Фосфор', '荧光绿', '蛍光グリーン', 'فسفوري', 'Fósforo', 'Fósforo', 'Fosforo', 'Fosfor', '인광')):
    AUTRES[code]['phosphore'] = nom
for code, nom in zip(('de', 'ru', 'zh', 'ja', 'ar', 'es', 'pt', 'it', 'pl', 'ko'), ('Ozean', 'Океан', '海洋', 'オーシャン', 'المحيط', 'Océano', 'Oceano', 'Oceano', 'Ocean', '바다')):
    AUTRES[code]['ocean'] = nom
for code, nom in zip(('de', 'ru', 'zh', 'ja', 'ar', 'es', 'pt', 'it', 'pl', 'ko'), ('Violette Nacht', 'Фиолетовая ночь', '紫夜', '紫の夜', 'ليل بنفسجي', 'Noche violeta', 'Noite violeta', 'Notte viola', 'Fioletowa noc', '보랏빛 밤')):
    AUTRES[code]['violet'] = nom
for code, nom in zip(('de', 'ru', 'zh', 'ja', 'ar', 'es', 'pt', 'it', 'pl', 'ko'), ('Sepia', 'Сепия', '棕褐色', 'セピア', 'بني داكن', 'Sepia', 'Sépia', 'Seppia', 'Sepia', '세피아')):
    AUTRES[code]['sepia'] = nom

for code, nom in zip(('de', 'ru', 'zh', 'ja', 'ar', 'es', 'pt', 'it', 'pl', 'ko'), ('MAC-Adresse', 'MAC-адрес', 'MAC 地址', 'MAC アドレス', 'عنوان MAC', 'Dirección MAC', 'Endereço MAC', 'Indirizzo MAC', 'Adres MAC', 'MAC 주소')):
    AUTRES[code]["si_mac"] = nom

# clé~fr~en puis les dix autres langues
CODES_3 = ("de", "ru", "zh", "ja", "ar", "es", "pt", "it", "pl", "ko")
TABLE_3 = r"""
annuler_analyse~⏹ Annuler l'analyse~⏹ Cancel scan~⏹ Analyse abbrechen~⏹ Отменить анализ~⏹ 取消分析~⏹ 分析を中止~⏹ إلغاء الفحص~⏹ Cancelar análisis~⏹ Cancelar análise~⏹ Annulla analisi~⏹ Anuluj analizę~⏹ 분석 취소
analyse_annulee~Analyse annulée.~Scan cancelled.~Analyse abgebrochen.~Анализ отменён.~分析已取消。~分析を中止しました。~أُلغي الفحص.~Análisis cancelado.~Análise cancelada.~Analisi annullata.~Analiza anulowana.~분석이 취소되었습니다.
apropos~À propos~About~Über~О программе~关于~バージョン情報~حول~Acerca de~Sobre~Informazioni~O programie~정보
lire_readme~Lire le README~Read the README~README lesen~Открыть README~查看 README~README を読む~قراءة README~Leer el README~Ler o README~Leggi il README~Otwórz README~README 읽기
ouvrir_erreurs~Journal d'erreurs~Error log~Fehlerprotokoll~Журнал ошибок~错误日志~エラーログ~سجل الأخطاء~Registro de errores~Registro de erros~Registro errori~Dziennik błędów~오류 로그
aucune_erreur~Aucune erreur enregistrée.~No error recorded.~Keine Fehler aufgezeichnet.~Ошибок не зафиксировано.~没有错误记录。~エラーの記録はありません。~لا توجد أخطاء مسجلة.~No hay errores registrados.~Nenhum erro registrado.~Nessun errore registrato.~Brak zapisanych błędów.~기록된 오류가 없습니다.
disque_details~      Température : {temp}  •  Usure : {usure}  •  Heures : {heures}~      Temperature: {temp}  •  Wear: {usure}  •  Hours: {heures}~      Temperatur: {temp}  •  Abnutzung: {usure}  •  Stunden: {heures}~      Температура: {temp}  •  Износ: {usure}  •  Часы: {heures}~      温度：{temp}  •  磨损：{usure}  •  通电小时：{heures}~      温度: {temp}  •  消耗: {usure}  •  使用時間: {heures}~      الحرارة: {temp}  •  الاستهلاك: {usure}  •  الساعات: {heures}~      Temperatura: {temp}  •  Desgaste: {usure}  •  Horas: {heures}~      Temperatura: {temp}  •  Desgaste: {usure}  •  Horas: {heures}~      Temperatura: {temp}  •  Usura: {usure}  •  Ore: {heures}~      Temperatura: {temp}  •  Zużycie: {usure}  •  Godziny: {heures}~      온도: {temp}  •  마모: {usure}  •  사용 시간: {heures}
rapport_html~📄 Rapport HTML~📄 HTML report~📄 HTML-Bericht~📄 HTML-отчёт~📄 HTML 报告~📄 HTML レポート~📄 تقرير HTML~📄 Informe HTML~📄 Relatório HTML~📄 Rapporto HTML~📄 Raport HTML~📄 HTML 보고서
rapport_titre~Rapport de maintenance~Maintenance report~Wartungsbericht~Отчёт об обслуживании~维护报告~メンテナンスレポート~تقرير الصيانة~Informe de mantenimiento~Relatório de manutenção~Rapporto di manutenzione~Raport konserwacji~유지 관리 보고서
rapport_avis~Contient le nom du PC et des adresses réseau : relisez avant de partager.~Contains the PC name and network addresses: review before sharing.~Enthält PC-Namen und Netzwerkadressen: vor dem Teilen prüfen.~Содержит имя ПК и сетевые адреса: проверьте перед отправкой.~包含计算机名和网络地址：分享前请检查。~PC 名とネットワークアドレスを含みます。共有前に確認してください。~يحتوي على اسم الحاسوب وعناوين الشبكة: راجعه قبل مشاركته.~Contiene el nombre del PC y direcciones de red: revíselo antes de compartirlo.~Contém o nome do PC e endereços de rede: revise antes de compartilhar.~Contiene il nome del PC e indirizzi di rete: controllalo prima di condividerlo.~Zawiera nazwę komputera i adresy sieciowe: sprawdź przed udostępnieniem.~PC 이름과 네트워크 주소가 포함되어 있으니 공유 전에 확인하세요.
rapport_ok~Rapport enregistré : {chemin}~Report saved: {chemin}~Bericht gespeichert: {chemin}~Отчёт сохранён: {chemin}~报告已保存：{chemin}~レポートを保存しました: {chemin}~تم حفظ التقرير: {chemin}~Informe guardado: {chemin}~Relatório salvo: {chemin}~Rapporto salvato: {chemin}~Zapisano raport: {chemin}~보고서 저장됨: {chemin}
op_net~Diagnostic réseau~Network test~Netzwerkdiagnose~Диагностика сети~网络诊断~ネットワーク診断~تشخيص الشبكة~Diagnóstico de red~Diagnóstico de rede~Diagnostica di rete~Diagnostyka sieci~네트워크 진단
aide_net~Teste la passerelle, Internet et le DNS. Environ 15 s.~Tests the gateway, internet and DNS. About 15 s.~Prüft Gateway, Internet und DNS. Ca. 15 s.~Проверяет шлюз, интернет и DNS. Около 15 с.~测试网关、互联网和 DNS。约 15 秒。~ゲートウェイ、インターネット、DNS を検査。約 15 秒。~يختبر البوابة والإنترنت وDNS. نحو 15 ثانية.~Prueba la puerta de enlace, Internet y DNS. Unos 15 s.~Testa o gateway, a internet e o DNS. Cerca de 15 s.~Verifica gateway, Internet e DNS. Circa 15 s.~Sprawdza bramę, internet i DNS. Ok. 15 s.~게이트웨이, 인터넷, DNS 검사. 약 15초.
net_gw~{icone} Passerelle {hote} : {recus}/4 réponses, {ms} ms~{icone} Gateway {hote}: {recus}/4 replies, {ms} ms~{icone} Gateway {hote}: {recus}/4 Antworten, {ms} ms~{icone} Шлюз {hote}: ответов {recus}/4, {ms} мс~{icone} 网关 {hote}：{recus}/4 次响应，{ms} ms~{icone} ゲートウェイ {hote}: 応答 {recus}/4、{ms} ms~{icone} البوابة {hote}: {recus}/4 ردود، {ms} ms~{icone} Puerta de enlace {hote}: {recus}/4 respuestas, {ms} ms~{icone} Gateway {hote}: {recus}/4 respostas, {ms} ms~{icone} Gateway {hote}: {recus}/4 risposte, {ms} ms~{icone} Brama {hote}: odpowiedzi {recus}/4, {ms} ms~{icone} 게이트웨이 {hote}: 응답 {recus}/4, {ms} ms
net_net~{icone} Internet {hote} : {recus}/4 réponses, {ms} ms~{icone} Internet {hote}: {recus}/4 replies, {ms} ms~{icone} Internet {hote}: {recus}/4 Antworten, {ms} ms~{icone} Интернет {hote}: ответов {recus}/4, {ms} мс~{icone} 互联网 {hote}：{recus}/4 次响应，{ms} ms~{icone} インターネット {hote}: 応答 {recus}/4、{ms} ms~{icone} الإنترنت {hote}: {recus}/4 ردود، {ms} ms~{icone} Internet {hote}: {recus}/4 respuestas, {ms} ms~{icone} Internet {hote}: {recus}/4 respostas, {ms} ms~{icone} Internet {hote}: {recus}/4 risposte, {ms} ms~{icone} Internet {hote}: odpowiedzi {recus}/4, {ms} ms~{icone} 인터넷 {hote}: 응답 {recus}/4, {ms} ms
net_dns~{icone} DNS {hote} : {ms} ms~{icone} DNS {hote}: {ms} ms~{icone} DNS {hote}: {ms} ms~{icone} DNS {hote}: {ms} мс~{icone} DNS {hote}：{ms} ms~{icone} DNS {hote}: {ms} ms~{icone} DNS {hote}: {ms} ms~{icone} DNS {hote}: {ms} ms~{icone} DNS {hote}: {ms} ms~{icone} DNS {hote}: {ms} ms~{icone} DNS {hote}: {ms} ms~{icone} DNS {hote}: {ms} ms
net_ok~Connexion fonctionnelle~Connection works~Verbindung funktioniert~Соединение работает~网络连接正常~接続は正常です~الاتصال يعمل~La conexión funciona~Conexão funcionando~Connessione funzionante~Połączenie działa~연결 정상
net_ping~Internet ne répond pas au ping : il est parfois bloqué volontairement. Si les sites ne s'ouvrent pas, redémarrez la box.~Internet does not answer ping: it is sometimes blocked on purpose. If websites do not open, restart the router.~Das Internet antwortet nicht auf Ping: Er ist manchmal absichtlich blockiert. Öffnen sich keine Seiten, den Router neu starten.~Интернет не отвечает на ping: иногда он намеренно заблокирован. Если сайты не открываются, перезагрузите роутер.~互联网未响应 ping：有时是有意屏蔽的。如果网站打不开，请重启路由器。~インターネットが ping に応答しません。意図的に遮断されている場合もあります。サイトが開かない場合はルーターを再起動してください。~الإنترنت لا يستجيب لأمر ping: قد يكون محجوبًا عمدًا. إذا لم تفتح المواقع، أعد تشغيل الموجّه.~Internet no responde al ping: a veces está bloqueado a propósito. Si las webs no abren, reinicia el router.~A internet não responde ao ping: às vezes ele é bloqueado de propósito. Se os sites não abrirem, reinicie o roteador.~Internet non risponde al ping: a volte è bloccato di proposito. Se i siti non si aprono, riavvia il router.~Internet nie odpowiada na ping: czasem jest celowo blokowany. Jeśli strony się nie otwierają, uruchom ponownie router.~인터넷이 ping에 응답하지 않습니다. 의도적으로 차단된 경우도 있습니다. 사이트가 열리지 않으면 공유기를 다시 시작하세요.
netfix_dernier_recours~En dernier recours, réinitialisez le réseau avec le bouton ci-dessous.~As a last resort, reset the network with the button below.~Als letzten Ausweg das Netzwerk mit der Schaltfläche unten zurücksetzen.~В крайнем случае сбросьте сеть кнопкой ниже.~最后的办法：使用下方按钮重置网络。~最後の手段として、下のボタンでネットワークをリセットしてください。~كحل أخير، أعد تعيين الشبكة بالزر أدناه.~Como último recurso, restablece la red con el botón de abajo.~Em último caso, redefina a rede com o botão abaixo.~Come ultima risorsa, reimposta la rete con il pulsante qui sotto.~W ostateczności zresetuj sieć przyciskiem poniżej.~마지막 수단으로 아래 버튼으로 네트워크를 초기화하세요.
net_aucune~Aucune connexion réseau active. Vérifiez le câble ou le Wi-Fi, puis la box.~No active network connection. Check the cable or Wi-Fi, then the router.~Keine aktive Netzwerkverbindung. Kabel oder WLAN prüfen, dann den Router.~Нет активного сетевого подключения. Проверьте кабель или Wi-Fi, затем роутер.~没有活动的网络连接。请检查网线或 Wi-Fi，然后检查路由器。~有効なネットワーク接続がありません。ケーブルか Wi-Fi、次にルーターを確認してください。~لا يوجد اتصال شبكة نشط. تحقق من الكابل أو Wi-Fi ثم من الموجّه.~No hay ninguna conexión de red activa. Revisa el cable o el Wi-Fi y después el router.~Nenhuma conexão de rede ativa. Verifique o cabo ou o Wi-Fi e depois o roteador.~Nessuna connessione di rete attiva. Controlla il cavo o il Wi-Fi, poi il router.~Brak aktywnego połączenia sieciowego. Sprawdź kabel lub Wi-Fi, a potem router.~활성 네트워크 연결이 없습니다. 케이블이나 Wi-Fi를 확인한 뒤 공유기를 확인하세요.
net_sans_reponse~Aucune réponse de la box ni d'Internet. Vérifiez le câble, le Wi-Fi ou la box.~No reply from the router or the internet. Check the cable, Wi-Fi or router.~Keine Antwort vom Router oder Internet. Kabel, WLAN oder Router prüfen.~Ни роутер, ни интернет не отвечают. Проверьте кабель, Wi-Fi или роутер.~路由器和互联网均无响应。请检查网线、Wi-Fi 或路由器。~ルーターもインターネットも応答しません。ケーブル、Wi-Fi、ルーターを確認してください。~لا رد من الموجّه ولا من الإنترنت. تحقق من الكابل أو Wi-Fi أو الموجّه.~Sin respuesta del router ni de Internet. Revisa el cable, el Wi-Fi o el router.~Sem resposta do roteador nem da internet. Verifique o cabo, o Wi-Fi ou o roteador.~Nessuna risposta dal router né da Internet. Controlla cavo, Wi-Fi o router.~Brak odpowiedzi z routera i z internetu. Sprawdź kabel, Wi-Fi lub router.~공유기와 인터넷 모두 응답이 없습니다. 케이블, Wi-Fi, 공유기를 확인하세요.
net_box_seule~La box répond, mais pas Internet. Redémarrez la box ; si la panne continue, contactez votre fournisseur d'accès.~The router answers, but the internet does not. Restart the router; if it persists, contact your provider.~Der Router antwortet, das Internet nicht. Router neu starten; bleibt die Störung, den Anbieter kontaktieren.~Роутер отвечает, а интернет нет. Перезагрузите роутер; если не поможет, обратитесь к провайдеру.~路由器有响应，但互联网没有。请重启路由器；若问题依旧，请联系网络运营商。~ルーターは応答しますが、インターネットは応答しません。ルーターを再起動し、直らない場合はプロバイダーに連絡してください。~الموجّه يستجيب لكن الإنترنت لا. أعد تشغيل الموجّه؛ وإذا استمرت المشكلة فاتصل بمزوّد الخدمة.~El router responde, pero Internet no. Reinicia el router; si el fallo continúa, contacta con tu proveedor.~O roteador responde, mas a internet não. Reinicie o roteador; se continuar, contate seu provedor.~Il router risponde, ma Internet no. Riavvia il router; se il problema resta, contatta il tuo provider.~Router odpowiada, ale internet nie. Uruchom ponownie router; jeśli to nie pomoże, skontaktuj się z dostawcą.~공유기는 응답하지만 인터넷은 응답하지 않습니다. 공유기를 다시 시작하고, 계속되면 통신사에 문의하세요.
net_dns_ko~Internet répond, mais les noms de sites ne sont pas trouvés. Il s'agit d'un problème de DNS.~The internet answers, but website names cannot be resolved. This is a DNS problem.~Das Internet antwortet, aber Seitennamen werden nicht gefunden. Es ist ein DNS-Problem.~Интернет отвечает, но имена сайтов не определяются. Это проблема DNS.~互联网有响应，但无法解析网站名称。这是 DNS 问题。~インターネットは応答しますが、サイト名を解決できません。DNS の問題です。~الإنترنت يستجيب لكن تعذّر العثور على أسماء المواقع. المشكلة في DNS.~Internet responde, pero no se encuentran los nombres de las webs. Es un problema de DNS.~A internet responde, mas os nomes dos sites não são encontrados. É um problema de DNS.~Internet risponde, ma i nomi dei siti non vengono trovati. È un problema di DNS.~Internet odpowiada, ale nazwy stron nie są znajdowane. To problem z DNS.~인터넷은 응답하지만 사이트 이름을 찾을 수 없습니다. DNS 문제입니다.
net_instable~Connexion instable : des réponses se perdent. Vérifiez le câble ou rapprochez-vous de la box en Wi-Fi.~Unstable connection: some replies are lost. Check the cable, or move closer to the router on Wi-Fi.~Instabile Verbindung: Antworten gehen verloren. Kabel prüfen oder bei WLAN näher an den Router gehen.~Соединение нестабильно: часть ответов теряется. Проверьте кабель или подойдите ближе к роутеру при Wi-Fi.~连接不稳定：部分回应丢失。请检查网线，使用 Wi-Fi 时请靠近路由器。~接続が不安定です。一部の応答が失われています。ケーブルを確認するか、Wi-Fi ならルーターに近づいてください。~الاتصال غير مستقر: تضيع بعض الردود. تحقق من الكابل أو اقترب من الموجّه عند استخدام Wi-Fi.~Conexión inestable: se pierden respuestas. Revisa el cable o acércate al router si usas Wi-Fi.~Conexão instável: algumas respostas se perdem. Verifique o cabo ou aproxime-se do roteador no Wi-Fi.~Connessione instabile: alcune risposte vanno perse. Controlla il cavo o avvicinati al router in Wi-Fi.~Niestabilne połączenie: część odpowiedzi ginie. Sprawdź kabel lub w Wi-Fi podejdź bliżej routera.~연결이 불안정합니다. 일부 응답이 손실됩니다. 케이블을 확인하거나 Wi-Fi라면 공유기에 가까이 가세요.
net_illisible~Le diagnostic n'a pas pu être réalisé.~The test could not be carried out.~Die Prüfung konnte nicht durchgeführt werden.~Не удалось выполнить проверку.~无法完成诊断。~診断を実行できませんでした。~تعذّر إجراء التشخيص.~No se pudo realizar el diagnóstico.~Não foi possível realizar o diagnóstico.~Impossibile eseguire la diagnosi.~Nie udało się przeprowadzić diagnostyki.~진단을 수행할 수 없습니다.
planif~Maintenance mensuelle planifiée~Scheduled monthly maintenance~Monatliche Wartung planen~Ежемесячное обслуживание~每月定时维护~毎月の定期メンテナンス~صيانة شهرية مجدولة~Mantenimiento mensual programado~Manutenção mensal agendada~Manutenzione mensile pianificata~Comiesięczna konserwacja~월간 예약 유지 관리
planif_info~Le 1er de chaque mois à 12:00 : nettoyage temporaire et analyse CHKDSK, sans fenêtre. Ignorée si le PC est éteint. Activer ?~On the 1st of each month at 12:00: temp cleanup and CHKDSK scan, with no window. Skipped if the PC is off. Enable?~Am 1. jedes Monats um 12:00: Temp-Bereinigung und CHKDSK, ohne Fenster. Entfällt, wenn der PC aus ist. Aktivieren?~1-го числа в 12:00: очистка временных файлов и CHKDSK без окна. Пропускается, если ПК выключен. Включить?~每月 1 日 12:00：清理临时文件并运行 CHKDSK，不显示窗口。关机则跳过。要启用吗？~毎月 1 日 12:00 に一時ファイル削除と CHKDSK を画面なしで実行します。PC が停止中は実行されません。有効にしますか？~في اليوم 1 من كل شهر الساعة 12:00: تنظيف الملفات المؤقتة وفحص CHKDSK دون نافذة. تُتخطى إذا كان الحاسوب مطفأ. تفعيل؟~El día 1 de cada mes a las 12:00: limpieza de temporales y CHKDSK, sin ventana. Se omite si el PC está apagado. ¿Activar?~No dia 1 de cada mês às 12:00: limpeza de temporários e CHKDSK, sem janela. Ignorada se o PC estiver desligado. Ativar?~Il 1° di ogni mese alle 12:00: pulizia temporanei e CHKDSK, senza finestra. Saltata se il PC è spento. Attivare?~1. dnia miesiąca o 12:00: czyszczenie plików tymczasowych i CHKDSK bez okna. Pomijane, gdy komputer jest wyłączony. Włączyć?~매월 1일 12:00에 임시 파일 정리와 CHKDSK를 창 없이 실행합니다. PC가 꺼져 있으면 건너뜁니다. 사용할까요?
planif_refus~Par sécurité, compilez l'application et placez le .exe dans « C:\Program Files » avant d'activer cette option.~For security, build the application and put the .exe in “C:\Program Files” before enabling this option.~Aus Sicherheitsgründen die .exe zuerst nach „C:\Program Files“ legen.~В целях безопасности сначала поместите .exe в «C:\Program Files».~出于安全考虑，请先将编译的 .exe 放入“C:\Program Files”。~安全のため、先に .exe を「C:\Program Files」に配置してください。~لأسباب أمنية، ضع ملف ‎.exe في «C:\Program Files» أولًا.~Por seguridad, coloque primero el .exe en «C:\Program Files».~Por segurança, coloque antes o .exe em “C:\Program Files”.~Per sicurezza, metti prima il file .exe in «C:\Program Files».~Ze względów bezpieczeństwa najpierw umieść plik .exe w „C:\Program Files”.~보안을 위해 먼저 .exe를 "C:\Program Files"에 두세요.
planif_erreur~La tâche planifiée n'a pas pu être modifiée.~The scheduled task could not be changed.~Die geplante Aufgabe konnte nicht geändert werden.~Не удалось изменить задачу планировщика.~无法修改计划任务。~タスクを変更できませんでした。~تعذّر تعديل المهمة المجدولة.~No se pudo modificar la tarea programada.~Não foi possível alterar a tarefa agendada.~Impossibile modificare l'attività pianificata.~Nie udało się zmienić zadania.~예약 작업을 변경할 수 없습니다.
"""
NOUVEAUX = {}
for ligne in TABLE_3.strip().splitlines():
    cle, fr, en, *textes = ligne.split("~")
    NOUVEAUX[cle] = (fr, en)
    for code, texte in zip(CODES_3, textes):
        AUTRES[code][cle] = texte

TABLE_4 = r"""
grp_diag~Diagnostic~Diagnostics~Diagnose~Диагностика~诊断~診断~التشخيص~Diagnóstico~Diagnóstico~Diagnostica~Diagnostyka~진단
op_events~Erreurs récentes de Windows~Recent Windows errors~Letzte Windows-Fehler~Недавние ошибки Windows~最近的 Windows 错误~最近の Windows エラー~أخطاء Windows الأخيرة~Errores recientes de Windows~Erros recentes do Windows~Errori recenti di Windows~Ostatnie błędy Windows~최근 Windows 오류
aide_events~Résume les erreurs importantes des 7 derniers jours. Lecture seule.~Summarises important errors from the last 7 days. Read-only.~Fasst wichtige Fehler der letzten 7 Tage zusammen. Nur Lesen.~Сводка важных ошибок за 7 дней. Только чтение.~汇总最近 7 天的重要错误。只读。~過去 7 日間の重要なエラーを要約します。読み取り専用。~يلخص الأخطاء المهمة في آخر 7 أيام. للقراءة فقط.~Resume los errores importantes de los últimos 7 días. Solo lectura.~Resume os erros importantes dos últimos 7 dias. Somente leitura.~Riassume gli errori importanti degli ultimi 7 giorni. Sola lettura.~Podsumowuje ważne błędy z 7 dni. Tylko odczyt.~최근 7일의 주요 오류를 요약합니다. 읽기 전용.
evt_aucun~Aucune erreur importante ces 7 derniers jours~No important error in the last 7 days~Keine wichtigen Fehler in den letzten 7 Tagen~За 7 дней важных ошибок нет~最近 7 天没有重要错误~過去 7 日間に重要なエラーはありません~لا أخطاء مهمة في آخر 7 أيام~Sin errores importantes en los últimos 7 días~Nenhum erro importante nos últimos 7 dias~Nessun errore importante negli ultimi 7 giorni~Brak ważnych błędów w ostatnich 7 dniach~최근 7일 동안 중요한 오류 없음
evt_resume~Erreurs relevées ces 7 derniers jours :~Errors found in the last 7 days:~Fehler der letzten 7 Tage:~Ошибки за 7 дней:~最近 7 天发现的错误：~過去 7 日間のエラー:~الأخطاء في آخر 7 أيام:~Errores de los últimos 7 días:~Erros dos últimos 7 dias:~Errori degli ultimi 7 giorni:~Błędy z ostatnich 7 dni:~최근 7일의 오류:
evt_bsod~Écrans bleus : {n} (dernier : {date})~Blue screens: {n} (last: {date})~Bluescreens: {n} (zuletzt: {date})~Синие экраны: {n} (последний: {date})~蓝屏：{n}（最近：{date}）~ブルースクリーン: {n}（最終: {date}）~الشاشات الزرقاء: {n} (الأخيرة: {date})~Pantallazos azules: {n} (último: {date})~Telas azuis: {n} (última: {date})~Schermate blu: {n} (ultima: {date})~Niebieskie ekrany: {n} (ostatni: {date})~블루 스크린: {n} (마지막: {date})
evt_arret~Arrêts brutaux (coupure, blocage) : {n} (dernier : {date})~Unexpected shutdowns (power loss, freeze): {n} (last: {date})~Unerwartete Abschaltungen: {n} (zuletzt: {date})~Внезапные выключения: {n} (последнее: {date})~意外关机：{n}（最近：{date}）~予期しないシャットダウン: {n}（最終: {date}）~إيقاف مفاجئ: {n} (الأخير: {date})~Apagados inesperados: {n} (último: {date})~Desligamentos inesperados: {n} (último: {date})~Arresti imprevisti: {n} (ultimo: {date})~Nieoczekiwane wyłączenia: {n} (ostatnie: {date})~예기치 않은 종료: {n} (마지막: {date})
evt_disque~Erreurs de disque : {n} (dernière : {date})~Disk errors: {n} (last: {date})~Datenträgerfehler: {n} (zuletzt: {date})~Ошибки диска: {n} (последняя: {date})~磁盘错误：{n}（最近：{date}）~ディスクエラー: {n}（最終: {date}）~أخطاء القرص: {n} (الأخير: {date})~Errores de disco: {n} (último: {date})~Erros de disco: {n} (último: {date})~Errori del disco: {n} (ultimo: {date})~Błędy dysku: {n} (ostatni: {date})~디스크 오류: {n} (마지막: {date})
evt_materiel~Erreurs matérielles (WHEA) : {n} (dernière : {date})~Hardware errors (WHEA): {n} (last: {date})~Hardwarefehler (WHEA): {n} (zuletzt: {date})~Аппаратные ошибки (WHEA): {n} (последняя: {date})~硬件错误 (WHEA)：{n}（最近：{date}）~ハードウェアエラー (WHEA): {n}（最終: {date}）~أخطاء العتاد (WHEA): {n} (الأخير: {date})~Errores de hardware (WHEA): {n} (último: {date})~Erros de hardware (WHEA): {n} (último: {date})~Errori hardware (WHEA): {n} (ultimo: {date})~Błędy sprzętowe (WHEA): {n} (ostatni: {date})~하드웨어 오류 (WHEA): {n} (마지막: {date})
evt_affichage~Pilote graphique relancé : {n} (dernière fois : {date})~Graphics driver reset: {n} (last: {date})~Grafiktreiber neu gestartet: {n} (zuletzt: {date})~Перезапуски видеодрайвера: {n} (последний: {date})~显卡驱动重置：{n}（最近：{date}）~グラフィックドライバーの再起動: {n}（最終: {date}）~إعادة تشغيل تعريف الرسوميات: {n} (الأخيرة: {date})~Reinicios del controlador gráfico: {n} (último: {date})~Reinícios do driver gráfico: {n} (último: {date})~Riavvii del driver grafico: {n} (ultimo: {date})~Restarty sterownika grafiki: {n} (ostatni: {date})~그래픽 드라이버 재설정: {n} (마지막: {date})
reboot_attente~💡 Windows attend un redémarrage. Redémarrez avant de lancer une réparation.~💡 Windows is waiting for a restart. Restart before running a repair.~💡 Windows wartet auf einen Neustart. Vor einer Reparatur neu starten.~💡 Windows ожидает перезагрузки. Перезагрузите перед восстановлением.~💡 Windows 正在等待重启。请在修复前重启。~💡 Windows は再起動待ちです。修復の前に再起動してください。~💡 Windows بانتظار إعادة التشغيل. أعد التشغيل قبل أي إصلاح.~💡 Windows espera un reinicio. Reinicie antes de reparar.~💡 O Windows aguarda uma reinicialização. Reinicie antes de reparar.~💡 Windows attende un riavvio. Riavvia prima di riparare.~💡 Windows czeka na ponowne uruchomienie. Zrób to przed naprawą.~💡 Windows가 다시 시작을 기다리고 있습니다. 복구 전에 다시 시작하세요.
op_drivers~Pilotes en problème~Driver problems~Treiberprobleme~Проблемы с драйверами~驱动程序问题~ドライバーの問題~مشاكل التعريفات~Problemas de controladores~Problemas de drivers~Problemi dei driver~Problemy ze sterownikami~드라이버 문제
aide_drivers~Liste les périphériques signalés en erreur par Windows. Lecture seule.~Lists devices Windows reports as faulty. Read-only.~Listet Geräte mit Fehlern auf. Nur Lesen.~Устройства с ошибками по данным Windows. Только чтение.~列出 Windows 报告异常的设备。只读。~Windows がエラーを報告したデバイスを一覧表示します。~يعرض الأجهزة التي يبلغ Windows عن خلل فيها.~Lista los dispositivos con errores. Solo lectura.~Lista os dispositivos com erro. Somente leitura.~Elenca i dispositivi con errori. Sola lettura.~Lista urządzeń zgłoszonych jako błędne. Tylko odczyt.~Windows가 오류로 보고한 장치를 표시합니다.
pil_aucun~Aucun périphérique en erreur~No device in error~Keine Geräte mit Fehlern~Неисправных устройств нет~没有异常设备~エラーのあるデバイスはありません~لا توجد أجهزة بها خلل~Ningún dispositivo con error~Nenhum dispositivo com erro~Nessun dispositivo con errori~Brak urządzeń z błędami~오류가 있는 장치 없음
pil_resume~Périphériques en erreur : {n}~Devices in error: {n}~Geräte mit Fehlern: {n}~Устройств с ошибками: {n}~异常设备：{n}~エラーのあるデバイス: {n}~أجهزة بها خلل: {n}~Dispositivos con error: {n}~Dispositivos com erro: {n}~Dispositivi con errori: {n}~Urządzenia z błędami: {n}~오류 장치: {n}
pil_10~{nom} : ne démarre pas (code {code})~{nom}: cannot start (code {code})~{nom}: startet nicht (Code {code})~{nom}: не запускается (код {code})~{nom}：无法启动（代码 {code}）~{nom}: 開始できません（コード {code}）~{nom}: لا يبدأ (الرمز {code})~{nom}: no puede iniciarse (código {code})~{nom}: não inicia (código {code})~{nom}: non si avvia (codice {code})~{nom}: nie uruchamia się (kod {code})~{nom}: 시작할 수 없음 (코드 {code})
pil_28~{nom} : pilote non installé (code {code})~{nom}: driver not installed (code {code})~{nom}: Treiber nicht installiert (Code {code})~{nom}: драйвер не установлен (код {code})~{nom}：未安装驱动（代码 {code}）~{nom}: ドライバー未インストール（コード {code}）~{nom}: التعريف غير مثبت (الرمز {code})~{nom}: controlador no instalado (código {code})~{nom}: driver não instalado (código {code})~{nom}: driver non installato (codice {code})~{nom}: brak sterownika (kod {code})~{nom}: 드라이버 미설치 (코드 {code})
pil_43~{nom} : arrêté après une erreur (code {code})~{nom}: stopped after reporting a problem (code {code})~{nom}: nach Fehler angehalten (Code {code})~{nom}: остановлено из-за ошибки (код {code})~{nom}：因错误已停止（代码 {code}）~{nom}: 問題により停止（コード {code}）~{nom}: توقف بعد خطأ (الرمز {code})~{nom}: detenido por un error (código {code})~{nom}: parado após um erro (código {code})~{nom}: arrestato dopo un errore (codice {code})~{nom}: zatrzymane po błędzie (kod {code})~{nom}: 오류로 중지됨 (코드 {code})
pil_autre~{nom} : erreur (code {code})~{nom}: error (code {code})~{nom}: Fehler (Code {code})~{nom}: ошибка (код {code})~{nom}：错误（代码 {code}）~{nom}: エラー（コード {code}）~{nom}: خطأ (الرمز {code})~{nom}: error (código {code})~{nom}: erro (código {code})~{nom}: errore (codice {code})~{nom}: błąd (kod {code})~{nom}: 오류 (코드 {code})
pil_inactif~{nom} : désactivé~{nom}: disabled~{nom}: deaktiviert~{nom}: отключено~{nom}：已禁用~{nom}: 無効~{nom}: معطل~{nom}: deshabilitado~{nom}: desativado~{nom}: disattivato~{nom}: wyłączone~{nom}: 사용 안 함
aide_clean~Mesure l'espace récupérable, puis vous choisissez quoi vider. La maintenance complète ne vide que les fichiers temporaires.~Measures reclaimable space, then you choose what to empty. Full maintenance only empties temporary files.~Misst den freigebbaren Platz, dann wählen Sie aus. Die komplette Wartung leert nur temporäre Dateien.~Оценивает место, затем вы выбираете. Полное обслуживание удаляет только временные файлы.~先统计可释放空间，再由您选择。完整维护仅清理临时文件。~解放できる容量を測定してから選択します。フルメンテナンスは一時ファイルのみです。~يقيس المساحة القابلة للتحرير ثم تختار. الصيانة الكاملة تحذف الملفات المؤقتة فقط.~Mide el espacio recuperable y usted elige. El mantenimiento completo solo borra temporales.~Mede o espaço recuperável e você escolhe. A manutenção completa só limpa temporários.~Misura lo spazio recuperabile, poi scegli. La manutenzione completa svuota solo i temporanei.~Mierzy miejsce, potem wybierasz. Pełna konserwacja usuwa tylko pliki tymczasowe.~확보 가능한 공간을 측정한 뒤 선택합니다. 전체 유지 관리는 임시 파일만 삭제합니다.
op_preview~Aperçu du nettoyage~Cleanup preview~Bereinigungsvorschau~Предпросмотр очистки~清理预览~クリーンアップのプレビュー~معاينة التنظيف~Vista previa de limpieza~Prévia da limpeza~Anteprima pulizia~Podgląd czyszczenia~정리 미리 보기
op_purge~Nettoyage~Cleanup~Bereinigung~Очистка~清理~クリーンアップ~التنظيف~Limpieza~Limpeza~Pulizia~Czyszczenie~정리
apercu_total~Espace récupérable : {taille}~Reclaimable space: {taille}~Freigebbarer Speicher: {taille}~Можно освободить: {taille}~可释放空间：{taille}~解放できる容量: {taille}~المساحة القابلة للتحرير: {taille}~Espacio recuperable: {taille}~Espaço recuperável: {taille}~Spazio recuperabile: {taille}~Do odzyskania: {taille}~확보 가능한 공간: {taille}
cat_temp~Fichiers temporaires (plus de 24 h)~Temporary files (older than 24 h)~Temporäre Dateien (älter als 24 h)~Временные файлы (старше 24 ч)~临时文件（超过 24 小时）~一時ファイル（24 時間以上前）~ملفات مؤقتة (أقدم من 24 ساعة)~Archivos temporales (más de 24 h)~Arquivos temporários (mais de 24 h)~File temporanei (oltre 24 h)~Pliki tymczasowe (starsze niż 24 h)~임시 파일 (24시간 경과)
cat_wu~Téléchargements de Windows Update~Windows Update downloads~Windows-Update-Downloads~Загрузки Центра обновления~Windows 更新下载文件~Windows Update のダウンロード~تنزيلات Windows Update~Descargas de Windows Update~Downloads do Windows Update~Download di Windows Update~Pobrane pliki Windows Update~Windows 업데이트 다운로드
cat_edge~Cache de Microsoft Edge~Microsoft Edge cache~Microsoft-Edge-Cache~Кэш Microsoft Edge~Microsoft Edge 缓存~Microsoft Edge のキャッシュ~ذاكرة Edge المؤقتة~Caché de Microsoft Edge~Cache do Microsoft Edge~Cache di Microsoft Edge~Pamięć podręczna Edge~Microsoft Edge 캐시
cat_chrome~Cache de Google Chrome~Google Chrome cache~Google-Chrome-Cache~Кэш Google Chrome~Google Chrome 缓存~Google Chrome のキャッシュ~ذاكرة Chrome المؤقتة~Caché de Google Chrome~Cache do Google Chrome~Cache di Google Chrome~Pamięć podręczna Chrome~Google Chrome 캐시
cat_firefox~Cache de Mozilla Firefox~Mozilla Firefox cache~Mozilla-Firefox-Cache~Кэш Mozilla Firefox~Mozilla Firefox 缓存~Mozilla Firefox のキャッシュ~ذاكرة Firefox المؤقتة~Caché de Mozilla Firefox~Cache do Mozilla Firefox~Cache di Mozilla Firefox~Pamięć podręczna Firefox~Mozilla Firefox 캐시
bloque_navigateur~fermez d'abord le navigateur~close the browser first~zuerst den Browser schließen~сначала закройте браузер~请先关闭浏览器~先にブラウザーを閉じてください~أغلق المتصفح أولًا~cierre antes el navegador~feche o navegador primeiro~chiudi prima il browser~najpierw zamknij przeglądarkę~먼저 브라우저를 닫으세요
bloque_reboot~redémarrage en attente~restart pending~Neustart ausstehend~ожидается перезагрузка~等待重启~再起動待ち~إعادة التشغيل معلقة~reinicio pendiente~reinicialização pendente~riavvio in sospeso~oczekuje na restart~다시 시작 대기 중
bloque_service~le service Windows n'a pas pu être arrêté~the Windows service could not be stopped~der Windows-Dienst ließ sich nicht beenden~не удалось остановить службу~无法停止 Windows 服务~サービスを停止できませんでした~تعذّر إيقاف خدمة Windows~no se pudo detener el servicio~não foi possível parar o serviço~impossibile arrestare il servizio~nie można zatrzymać usługi~서비스를 중지할 수 없음
avis_nettoyage~Cochez ce que vous voulez vider. Les mots de passe, cookies et historiques ne sont pas touchés. Pour Edge, pensez à quitter aussi ses processus en arrière-plan.~Tick what you want to empty. Passwords, cookies and history are not touched. For Edge, also quit its background processes.~Wählen Sie aus. Passwörter, Cookies und Verlauf bleiben erhalten. Bei Edge auch Hintergrundprozesse beenden.~Отметьте, что очистить. Пароли, cookie и история не затрагиваются. Для Edge завершите и фоновые процессы.~勾选要清理的项目。不会删除密码、Cookie 和历史记录。Edge 还需退出后台进程。~削除する項目を選択してください。パスワード、Cookie、履歴は残ります。Edge はバックグラウンド処理も終了してください。~حدد ما تريد حذفه. لا تُمس كلمات المرور وملفات الارتباط والسجل. أنهِ أيضًا عمليات Edge في الخلفية.~Marque lo que quiere vaciar. No se tocan contraseñas, cookies ni historial. En Edge, cierre también los procesos en segundo plano.~Marque o que deseja limpar. Senhas, cookies e histórico não são tocados. No Edge, encerre também os processos em segundo plano.~Seleziona cosa svuotare. Password, cookie e cronologia restano. Per Edge chiudi anche i processi in background.~Zaznacz, co wyczyścić. Hasła, pliki cookie i historia zostają. W Edge zakończ też procesy w tle.~비울 항목을 선택하세요. 암호, 쿠키, 기록은 유지됩니다. Edge는 백그라운드 프로세스도 종료하세요.
selection_cat~Sélection : {n} — {taille}~Selected: {n} — {taille}~Ausgewählt: {n} — {taille}~Выбрано: {n} — {taille}~已选：{n} — {taille}~選択: {n} — {taille}~المحدد: {n} — {taille}~Seleccionado: {n} — {taille}~Selecionado: {n} — {taille}~Selezionati: {n} — {taille}~Wybrano: {n} — {taille}~선택: {n} — {taille}
nettoyer~Nettoyer~Clean~Bereinigen~Очистить~清理~クリーンアップ~تنظيف~Limpiar~Limpar~Pulisci~Wyczyść~정리
confirmer_nettoyage~Supprimer définitivement environ {taille} ?~Permanently delete about {taille}?~Etwa {taille} endgültig löschen?~Удалить безвозвратно около {taille}?~要永久删除约 {taille} 吗？~約 {taille} を完全に削除しますか？~حذف نحو {taille} نهائيًا؟~¿Eliminar definitivamente unos {taille}?~Excluir permanentemente cerca de {taille}?~Eliminare definitivamente circa {taille}?~Trwale usunąć około {taille}?~약 {taille}를 영구 삭제할까요?
fichiers_ignores~Fichiers laissés car en cours d'utilisation ou protégés : {n}~Files skipped (in use or protected): {n}~Übersprungene Dateien (in Benutzung oder geschützt): {n}~Пропущено файлов (заняты или защищены): {n}~跳过的文件（占用或受保护）：{n}~スキップしたファイル（使用中または保護）: {n}~ملفات متروكة (قيد الاستخدام أو محمية): {n}~Archivos omitidos (en uso o protegidos): {n}~Arquivos ignorados (em uso ou protegidos): {n}~File saltati (in uso o protetti): {n}~Pominięte pliki (używane lub chronione): {n}~건너뛴 파일 (사용 중 또는 보호): {n}
"""
for ligne in TABLE_4.strip().splitlines():
    cle, fr, en, *textes = ligne.split("~")
    NOUVEAUX[cle] = (fr, en)
    for code, texte in zip(CODES_3, textes):
        AUTRES[code][cle] = texte

TABLE_5 = r"""
duree~⏱ Durée : {s} s~⏱ Duration: {s} s~⏱ Dauer: {s} s~⏱ Длительность: {s} с~⏱ 耗时：{s} 秒~⏱ 所要時間: {s} 秒~⏱ المدة: {s} ث~⏱ Duración: {s} s~⏱ Duração: {s} s~⏱ Durata: {s} s~⏱ Czas: {s} s~⏱ 소요 시간: {s}초
lectures~Lectures en parallèle : {n}~Parallel reads: {n}~Parallele Lesevorgänge: {n}~Параллельных чтений: {n}~并行读取数：{n}~並列読み取り数: {n}~القراءات المتوازية: {n}~Lecturas en paralelo: {n}~Leituras em paralelo: {n}~Letture in parallelo: {n}~Równoległe odczyty: {n}~병렬 읽기: {n}
lectures_paralleles~Lectures en parallèle~Parallel checks~Parallele Prüfungen~Параллельные проверки~并行检查~並列チェック~فحوصات متوازية~Comprobaciones en paralelo~Verificações em paralelo~Controlli in parallelo~Równoległe sprawdzanie~병렬 검사
"""
for ligne in TABLE_5.strip().splitlines():
    cle, fr, en, *textes = ligne.split("~")
    NOUVEAUX[cle] = (fr, en)
    for code, texte in zip(CODES_3, textes):
        AUTRES[code][cle] = texte

TABLE_6 = r"""
notifications~Alertes de fin (opérations longues)~End alerts (long operations)~Abschlussmeldungen (lange Vorgänge)~Оповещения по завершении (долгие операции)~完成提醒（耗时操作）~完了通知（時間のかかる操作）~تنبيهات الانتهاء (العمليات الطويلة)~Avisos al terminar (operaciones largas)~Alertas de conclusão (operações longas)~Avvisi di fine (operazioni lunghe)~Powiadomienia o zakończeniu (długie zadania)~완료 알림 (긴 작업)
effacer~🗑 Effacer~🗑 Clear~🗑 Leeren~🗑 Очистить~🗑 清空~🗑 消去~🗑 مسح~🗑 Borrar~🗑 Limpar~🗑 Cancella~🗑 Wyczyść~🗑 지우기
confirmer_effacer~Effacer le journal et les résultats de la session ?~Clear the log and this session's results?~Protokoll und Sitzungsergebnisse löschen?~Очистить журнал и результаты сеанса?~要清空日志和本次会话结果吗？~ログと今回の結果を消去しますか？~مسح السجل ونتائج هذه الجلسة؟~¿Borrar el registro y los resultados de la sesión?~Limpar o registro e os resultados da sessão?~Cancellare il registro e i risultati della sessione?~Wyczyścić dziennik i wyniki sesji?~로그와 이번 세션 결과를 지울까요?
band_libre~💽 {libre} libres ({pct} %)~💽 {libre} free ({pct} %)~💽 {libre} frei ({pct} %)~💽 свободно {libre} ({pct} %)~💽 可用 {libre}（{pct} %）~💽 空き {libre}（{pct} %）~💽 المتاح {libre} ({pct} %)~💽 {libre} libres ({pct} %)~💽 {libre} livres ({pct} %)~💽 {libre} liberi ({pct} %)~💽 wolne {libre} ({pct} %)~💽 여유 {libre} ({pct} %)
band_maintenance~🛠 Dernière maintenance : {quand}~🛠 Last maintenance: {quand}~🛠 Letzte Wartung: {quand}~🛠 Последнее обслуживание: {quand}~🛠 上次维护：{quand}~🛠 前回のメンテナンス: {quand}~🛠 آخر صيانة: {quand}~🛠 Último mantenimiento: {quand}~🛠 Última manutenção: {quand}~🛠 Ultima manutenzione: {quand}~🛠 Ostatnia konserwacja: {quand}~🛠 마지막 유지 관리: {quand}
band_reboot~🔄 Redémarrage en attente~🔄 Restart pending~🔄 Neustart ausstehend~🔄 Ожидается перезагрузка~🔄 等待重启~🔄 再起動待ち~🔄 إعادة التشغيل معلقة~🔄 Reinicio pendiente~🔄 Reinicialização pendente~🔄 Riavvio in sospeso~🔄 Oczekuje na restart~🔄 다시 시작 대기 중
"""
for ligne in TABLE_6.strip().splitlines():
    cle, fr, en, *textes = ligne.split("~")
    NOUVEAUX[cle] = (fr, en)
    for code, texte in zip(CODES_3, textes):
        AUTRES[code][cle] = texte

cle, fr, en, *textes = "analyse_demarrage~Analyse au démarrage~Check at startup~Prüfung beim Start~Проверка при запуске~启动时检查~起動時にチェック~فحص عند بدء التشغيل~Análisis al iniciar~Análise ao iniciar~Analisi all'avvio~Sprawdzanie przy starcie~시작 시 검사".split("~")
NOUVEAUX[cle] = (fr, en)
for code, texte in zip(CODES_3, textes):
    AUTRES[code][cle] = texte

TABLE_7 = r"""
perso~Personnalisé…~Custom…~Benutzerdefiniert…~Своя…~自定义…~カスタム…~مخصص…~Personalizado…~Personalizado…~Personalizzato…~Własny…~사용자 지정…
perso_titre~Thème personnalisé~Custom theme~Eigenes Design~Своя тема~自定义主题~カスタムテーマ~سمة مخصصة~Tema personalizado~Tema personalizado~Tema personalizzato~Własny motyw~사용자 지정 테마
perso_base~Partir du thème :~Start from theme:~Ausgehend von:~Взять за основу:~以此主题为基础：~ベースにするテーマ:~ابدأ من السمة:~Partir del tema:~Partir do tema:~Parti dal tema:~Zacznij od motywu:~기준 테마:
perso_interface~Interface~Interface~Oberfläche~Интерфейс~界面~画面~الواجهة~Interfaz~Interface~Interfaccia~Interfejs~인터페이스
perso_journal~Journal~Log~Protokoll~Журнал~日志~ログ~السجل~Registro~Registro~Registro~Dziennik~로그
perso_apercu~Aperçu~Preview~Vorschau~Предпросмотр~预览~プレビュー~معاينة~Vista previa~Prévia~Anteprima~Podgląd~미리 보기
perso_appliquer~Appliquer~Apply~Übernehmen~Применить~应用~適用~تطبيق~Aplicar~Aplicar~Applica~Zastosuj~적용
perso_contraste~⚠️ Contraste faible : {noms}~⚠️ Low contrast: {noms}~⚠️ Schwacher Kontrast: {noms}~⚠️ Слабый контраст: {noms}~⚠️ 对比度低：{noms}~⚠️ コントラストが低い: {noms}~⚠️ تباين ضعيف: {noms}~⚠️ Contraste bajo: {noms}~⚠️ Contraste baixo: {noms}~⚠️ Contrasto basso: {noms}~⚠️ Słaby kontrast: {noms}~⚠️ 대비 낮음: {noms}
c_fond~Fond~Background~Hintergrund~Фон~背景~背景~الخلفية~Fondo~Fundo~Sfondo~Tło~배경
c_zone~Panneaux et boutons~Panels and buttons~Flächen und Schaltflächen~Панели и кнопки~面板和按钮~パネルとボタン~اللوحات والأزرار~Paneles y botones~Painéis e botões~Pannelli e pulsanti~Panele i przyciski~패널과 버튼
c_texte~Texte~Text~Text~Текст~文字~文字~النص~Texto~Texto~Testo~Tekst~텍스트
c_discret~Texte secondaire~Secondary text~Sekundärtext~Вторичный текст~次要文字~補助テキスト~نص ثانوي~Texto secundario~Texto secundário~Testo secondario~Tekst pomocniczy~보조 텍스트
c_bord~Bordures~Borders~Rahmen~Границы~边框~枠線~الحدود~Bordes~Bordas~Bordi~Obramowania~테두리
c_accent~Accent (bouton principal)~Accent (main button)~Akzent (Hauptschaltfläche)~Акцент (главная кнопка)~强调色（主按钮）~アクセント（メインボタン）~لون التمييز (الزر الرئيسي)~Acento (botón principal)~Destaque (botão principal)~Accento (pulsante principale)~Akcent (główny przycisk)~강조색 (주 버튼)
c_barre~Barre de progression~Progress bar~Fortschrittsbalken~Индикатор выполнения~进度条~進行状況バー~شريط التقدم~Barra de progreso~Barra de progresso~Barra di avanzamento~Pasek postępu~진행 표시줄
c_titre~Titres~Headings~Überschriften~Заголовки~标题~見出し~العناوين~Títulos~Títulos~Titoli~Nagłówki~제목
c_ok~Réussite~Success~Erfolg~Успех~成功~成功~النجاح~Éxito~Sucesso~Riuscita~Powodzenie~성공
c_erreur~Erreurs~Errors~Fehler~Ошибки~错误~エラー~الأخطاء~Errores~Erros~Errori~Błędy~오류
c_commande~Commandes~Commands~Befehle~Команды~命令~コマンド~الأوامر~Comandos~Comandos~Comandi~Polecenia~명령
c_alerte~Avertissements~Warnings~Warnungen~Предупреждения~警告~警告~التحذيرات~Advertencias~Avisos~Avvisi~Ostrzeżenia~경고
"""
for ligne in TABLE_7.strip().splitlines():
    cle, fr, en, *textes = ligne.split("~")
    NOUVEAUX[cle] = (fr, en)
    for code, texte in zip(CODES_3, textes):
        AUTRES[code][cle] = texte

TABLE_8 = r"""
disque_ecrit~Écrit : {to} To~Written: {to} TB~Geschrieben: {to} TB~Записано: {to} ТБ~写入量：{to} TB~総書き込み量: {to} TB~المكتوب: {to} TB~Escrito: {to} TB~Gravado: {to} TB~Scritti: {to} TB~Zapisano: {to} TB~기록량: {to} TB
signe_erreurs~Erreurs de support : {n} — sauvegardez vos données~Media errors: {n} — back up your data~Medienfehler: {n} — Daten sichern~Ошибки носителя: {n} — сделайте копию данных~介质错误：{n} — 请备份数据~メディアエラー: {n} — データを保存してください~أخطاء الوسائط: {n} — انسخ بياناتك احتياطيًا~Errores de soporte: {n} — haga una copia de seguridad~Erros de mídia: {n} — faça backup~Errori del supporto: {n} — esegui un backup~Błędy nośnika: {n} — zrób kopię danych~미디어 오류: {n} — 데이터를 백업하세요
signe_reserve~Réserve de cellules faible : {n} % — prévoyez le remplacement~Low spare capacity: {n} % — plan a replacement~Geringe Reservekapazität: {n} % — Ersatz einplanen~Мало резервных ячеек: {n} % — планируйте замену~备用空间不足：{n} % — 请准备更换~予備領域が不足: {n} % — 交換を検討してください~السعة الاحتياطية منخفضة: {n} % — خطط للاستبدال~Reserva de celdas baja: {n} % — planifique el reemplazo~Reserva de células baixa: {n} % — planeje a troca~Riserva di celle bassa: {n} % — prevedi la sostituzione~Niska rezerwa komórek: {n} % — zaplanuj wymianę~예비 용량 부족: {n} % — 교체를 준비하세요
signe_critique~Le disque signale une alerte critique (code {n}) — sauvegardez vos données~The drive reports a critical warning (code {n}) — back up your data~Kritische Warnung des Laufwerks (Code {n}) — Daten sichern~Диск сообщает о критической проблеме (код {n}) — сделайте копию~硬盘报告严重警告（代码 {n}）— 请备份数据~ドライブが重大な警告を報告（コード {n}）— データを保存してください~القرص يبلغ عن تحذير حرج (الرمز {n}) — انسخ بياناتك~El disco indica una alerta crítica (código {n}) — haga una copia~O disco indica um alerta crítico (código {n}) — faça backup~Il disco segnala un avviso critico (codice {n}) — esegui un backup~Dysk zgłasza alarm krytyczny (kod {n}) — zrób kopię~드라이브 위험 경고 (코드 {n}) — 데이터를 백업하세요
signe_realloues~Secteurs réalloués : {n} — à surveiller~Reallocated sectors: {n} — keep an eye on it~Neu zugewiesene Sektoren: {n} — beobachten~Переназначенные секторы: {n} — следите~重映射扇区：{n} — 请留意~代替処理済みセクタ: {n} — 注意してください~القطاعات المعاد تخصيصها: {n} — راقبها~Sectores reasignados: {n} — vigílelo~Setores realocados: {n} — fique atento~Settori riallocati: {n} — da tenere d'occhio~Realokowane sektory: {n} — obserwuj~재할당 섹터: {n} — 지켜보세요
signe_instables~Secteurs instables ou illisibles : {n} — sauvegardez vos données~Unstable or unreadable sectors: {n} — back up your data~Instabile oder unlesbare Sektoren: {n} — Daten sichern~Нестабильные или нечитаемые секторы: {n} — сделайте копию~不稳定或无法读取的扇区：{n} — 请备份数据~不安定または読めないセクタ: {n} — データを保存してください~قطاعات غير مستقرة أو غير مقروءة: {n} — انسخ بياناتك~Sectores inestables o ilegibles: {n} — haga una copia~Setores instáveis ou ilegíveis: {n} — faça backup~Settori instabili o illeggibili: {n} — esegui un backup~Niestabilne lub nieczytelne sektory: {n} — zrób kopię~불안정하거나 읽을 수 없는 섹터: {n} — 데이터를 백업하세요
"""
for ligne in TABLE_8.strip().splitlines():
    cle, fr, en, *textes = ligne.split("~")
    NOUVEAUX[cle] = (fr, en)
    for code, texte in zip(CODES_3, textes):
        AUTRES[code][cle] = texte

# version 1.17 : compteurs de démarrage des disques, thème « CX tribute »
TABLE_9 = r"""
disque_demarrages~      Démarrages : {n}  •  Arrêts brutaux : {brutaux}~      Power cycles: {n}  •  Unsafe shutdowns: {brutaux}~      Einschaltvorgänge: {n}  •  Unsichere Abschaltungen: {brutaux}~      Включения: {n}  •  Аварийные отключения: {brutaux}~      通电次数：{n}  •  异常断电：{brutaux}~      電源投入回数: {n}  •  不正な電源断: {brutaux}~      مرات التشغيل: {n}  •  الإيقاف المفاجئ: {brutaux}~      Encendidos: {n}  •  Apagados bruscos: {brutaux}~      Inicializações: {n}  •  Desligamentos inesperados: {brutaux}~      Accensioni: {n}  •  Spegnimenti improvvisi: {brutaux}~      Uruchomienia: {n}  •  Nagłe wyłączenia: {brutaux}~      전원 켠 횟수: {n}  •  비정상 종료: {brutaux}
"""
for ligne in TABLE_9.strip().splitlines():
    cle, fr, en, *textes = ligne.split("~")
    NOUVEAUX[cle] = (fr, en)
    for code, texte in zip(CODES_3, textes):
        AUTRES[code][cle] = texte
for code in CODES_3:
    AUTRES[code]["cx"] = "CX tribute"

TABLE_10 = r"""
apropos_desc~Nettoyage, réparation et diagnostic de Windows~Windows cleanup, repair and diagnostics~Windows bereinigen, reparieren und prüfen~Очистка, восстановление и диагностика Windows~Windows 清理、修复与诊断~Windows のクリーンアップ・修復・診断~تنظيف Windows وإصلاحه وتشخيصه~Limpieza, reparación y diagnóstico de Windows~Limpeza, reparo e diagnóstico do Windows~Pulizia, riparazione e diagnostica di Windows~Czyszczenie, naprawa i diagnostyka systemu Windows~Windows 정리, 복구 및 진단
"""
for ligne in TABLE_10.strip().splitlines():
    cle, fr, en, *textes = ligne.split("~")
    NOUVEAUX[cle] = (fr, en)
    for code, texte in zip(CODES_3, textes):
        AUTRES[code][cle] = texte

# version 1.19 : entrées orphelines du registre
TABLE_11 = r"""
op_orphans~Entrées orphelines~Orphaned entries~Verwaiste Einträge~Потерянные записи~无效注册表项~孤立した項目~إدخالات يتيمة~Entradas huérfanas~Entradas órfãs~Voci orfane~Osierocone wpisy~분리된 항목
aide_orphans~Entrées du registre qui désignent un programme disparu.~Registry entries pointing to a program that no longer exists.~Registrierungseinträge, die auf ein nicht mehr vorhandenes Programm verweisen.~Записи реестра, указывающие на отсутствующую программу.~指向已不存在程序的注册表项。~存在しないプログラムを指すレジストリ項目。~إدخالات في السجل تشير إلى برنامج لم يعد موجودًا.~Entradas del registro que apuntan a un programa desaparecido.~Entradas do registro que apontam para um programa inexistente.~Voci del registro che puntano a un programma scomparso.~Wpisy rejestru wskazujące nieistniejący program.~없는 프로그램을 가리키는 레지스트리 항목.
orph_info~Seules les entrées dont le programme est introuvable sont listées. Cochez celles à supprimer : une sauvegarde est créée avant. Cela ne rend pas le PC plus rapide.~Only entries whose program cannot be found are listed. Tick those to delete: a backup is made first. This will not make the PC faster.~Nur Einträge, deren Programm fehlt, werden aufgelistet. Markieren Sie die zu löschenden: Vorher wird eine Sicherung erstellt. Der PC wird dadurch nicht schneller.~Показаны только записи, программа которых не найдена. Отметьте удаляемые: сначала создаётся резервная копия. Компьютер от этого быстрее не станет.~仅列出找不到对应程序的项目。勾选要删除的项目：删除前会先备份。这不会让电脑变快。~プログラムが見つからない項目のみ表示します。削除する項目にチェックしてください。事前にバックアップします。PC が速くなるわけではありません。~تُعرض فقط الإدخالات التي لا يوجد برنامجها. حدّد ما تريد حذفه: تُنشأ نسخة احتياطية أولًا. لن يجعل هذا الحاسوب أسرع.~Solo se listan las entradas cuyo programa no se encuentra. Marque las que desea eliminar: antes se crea una copia de seguridad. El PC no será más rápido.~Só são listadas entradas cujo programa não foi encontrado. Marque as que deseja excluir: um backup é criado antes. O PC não ficará mais rápido.~Sono elencate solo le voci il cui programma non si trova. Seleziona quelle da eliminare: prima viene creato un backup. Il PC non diventerà più veloce.~Wyświetlane są tylko wpisy, których programu nie znaleziono. Zaznacz do usunięcia: najpierw powstaje kopia zapasowa. Komputer nie przyspieszy.~프로그램을 찾을 수 없는 항목만 표시됩니다. 삭제할 항목을 선택하세요. 먼저 백업이 생성됩니다. PC가 빨라지지는 않습니다.
orph_colonnes~Nom|Type|Fichier introuvable|Emplacement dans le registre~Name|Type|Missing file|Registry location~Name|Typ|Fehlende Datei|Ort in der Registrierung~Имя|Тип|Отсутствующий файл|Раздел реестра~名称|类型|缺失的文件|注册表位置~名前|種類|見つからないファイル|レジストリの場所~الاسم|النوع|الملف المفقود|الموقع في السجل~Nombre|Tipo|Archivo no encontrado|Ubicación en el registro~Nome|Tipo|Arquivo ausente|Local no registro~Nome|Tipo|File mancante|Posizione nel registro~Nazwa|Typ|Brakujący plik|Miejsce w rejestrze~이름|종류|없는 파일|레지스트리 위치
orph_desinstall~Logiciel désinstallé~Uninstalled software~Deinstallierte Software~Удалённая программа~已卸载的软件~アンインストール済み~برنامج أُزيل~Programa desinstalado~Programa desinstalado~Programma disinstallato~Odinstalowany program~제거된 프로그램
orph_demarrage~Démarrage automatique~Startup entry~Autostart~Автозагрузка~开机启动~スタートアップ~بدء تلقائي~Inicio automático~Inicialização automática~Avvio automatico~Autostart~시작 프로그램
orph_apppaths~Raccourci d'exécution~App Paths shortcut~App-Paths-Eintrag~Путь приложения~应用路径~アプリのパス~مسار التطبيق~Ruta de aplicación~Caminho de aplicativo~Percorso applicazione~Ścieżka aplikacji~앱 경로
orph_rien~Aucune entrée orpheline trouvée.~No orphaned entry found.~Keine verwaisten Einträge gefunden.~Потерянные записи не найдены.~未发现无效项目。~孤立した項目はありません。~لم يُعثر على إدخالات يتيمة.~No se encontraron entradas huérfanas.~Nenhuma entrada órfã encontrada.~Nessuna voce orfana trovata.~Nie znaleziono osieroconych wpisów.~분리된 항목이 없습니다.
orph_supprimer~Supprimer la sélection…~Delete selected…~Auswahl löschen…~Удалить выбранное…~删除所选…~選択項目を削除…~حذف المحدد…~Eliminar selección…~Excluir selecionados…~Elimina selezionati…~Usuń zaznaczone…~선택 항목 삭제…
orph_restaurer~Restaurer la dernière sauvegarde~Restore last backup~Letzte Sicherung wiederherstellen~Восстановить последнюю копию~还原上次备份~直前のバックアップを復元~استعادة آخر نسخة احتياطية~Restaurar la última copia~Restaurar último backup~Ripristina ultimo backup~Przywróć ostatnią kopię~마지막 백업 복원
orph_confirmer~Supprimer {n} entrée(s) du registre ?~Delete {n} registry entry(ies)?~{n} Registrierungseintrag/-einträge löschen?~Удалить записи реестра: {n}?~要删除 {n} 个注册表项吗？~レジストリ項目 {n} 件を削除しますか？~حذف {n} من إدخالات السجل؟~¿Eliminar {n} entrada(s) del registro?~Excluir {n} entrada(s) do registro?~Eliminare {n} voce/i dal registro?~Usunąć wpisy rejestru: {n}?~레지스트리 항목 {n}개를 삭제할까요?
orph_supprime~{n} entrée(s) supprimée(s).~{n} entry(ies) deleted.~{n} Eintrag/Einträge gelöscht.~Удалено записей: {n}.~已删除 {n} 项。~{n} 件を削除しました。~حُذف {n}.~{n} entrada(s) eliminada(s).~{n} entrada(s) excluída(s).~{n} voce/i eliminata/e.~Usunięto wpisów: {n}.~{n}개 삭제됨.
orph_sauvegarde~Sauvegarde~Backup~Sicherung~Копия~备份~バックアップ~النسخة الاحتياطية~Copia~Backup~Backup~Kopia~백업
orph_confirmer_restaurer~Restaurer la sauvegarde {nom} ?~Restore backup {nom}?~Sicherung {nom} wiederherstellen?~Восстановить копию {nom}?~要还原备份 {nom} 吗？~バックアップ {nom} を復元しますか？~استعادة النسخة {nom}؟~¿Restaurar la copia {nom}?~Restaurar o backup {nom}?~Ripristinare il backup {nom}?~Przywrócić kopię {nom}?~백업 {nom}을(를) 복원할까요?
orph_restaure~{n} entrée(s) restaurée(s).~{n} entry(ies) restored.~{n} Eintrag/Einträge wiederhergestellt.~Восстановлено записей: {n}.~已还原 {n} 项。~{n} 件を復元しました。~استُعيد {n}.~{n} entrada(s) restaurada(s).~{n} entrada(s) restaurada(s).~{n} voce/i ripristinata/e.~Przywrócono wpisów: {n}.~{n}개 복원됨.
orph_echec~Opération impossible.~The operation failed.~Vorgang fehlgeschlagen.~Операция не выполнена.~操作失败。~操作に失敗しました。~تعذّرت العملية.~No se pudo realizar la operación.~Falha na operação.~Operazione non riuscita.~Operacja nie powiodła się.~작업에 실패했습니다.
"""
for ligne in TABLE_11.strip().splitlines():
    cle, fr, en, *textes = ligne.split("~")
    NOUVEAUX[cle] = (fr, en)
    for code, texte in zip(CODES_3, textes):
        AUTRES[code][cle] = texte

# version 1.23 : page GitHub et nouvelles versions
TABLE_12 = r"""
page_github~Page GitHub~GitHub page~GitHub-Seite~Страница GitHub~GitHub 页面~GitHub ページ~صفحة GitHub~Página de GitHub~Página no GitHub~Pagina GitHub~Strona GitHub~GitHub 페이지
chercher_maj~Rechercher une mise à jour~Check for a new version~Nach neuer Version suchen~Проверить новую версию~检查新版本~新しいバージョンを確認~البحث عن إصدار جديد~Buscar actualización~Procurar atualização~Cerca aggiornamenti~Sprawdź aktualizacje~새 버전 확인
maj_auto~Signaler les nouvelles versions~Notify me of new versions~Neue Versionen melden~Сообщать о новых версиях~有新版本时提醒~新しいバージョンを通知~الإشعار بالإصدارات الجديدة~Avisar de nuevas versiones~Avisar sobre novas versões~Segnala nuove versioni~Powiadamiaj o nowych wersjach~새 버전 알림
maj_question~Vérifier au démarrage si une nouvelle version de l'application existe ? Une requête est alors envoyée à GitHub. Modifiable dans ⚙️.~Check at startup whether a new version of the app exists? A request is then sent to GitHub. You can change this in ⚙️.~Beim Start prüfen, ob es eine neue Version gibt? Dazu wird eine Anfrage an GitHub gesendet. Änderbar unter ⚙️.~Проверять при запуске наличие новой версии? При этом отправляется запрос на GitHub. Изменить можно в ⚙️.~启动时检查是否有新版本吗？将向 GitHub 发送请求。可在 ⚙️ 中更改。~起動時に新しいバージョンを確認しますか？GitHub に問い合わせます。⚙️ で変更できます。~هل تريد التحقق عند التشغيل من وجود إصدار جديد؟ يُرسل طلب إلى GitHub. يمكن تغيير ذلك من ⚙️.~¿Comprobar al iniciar si hay una nueva versión? Se envía una consulta a GitHub. Se puede cambiar en ⚙️.~Verificar ao iniciar se há uma nova versão? Uma solicitação é enviada ao GitHub. Pode ser alterado em ⚙️.~Controllare all'avvio se esiste una nuova versione? Viene inviata una richiesta a GitHub. Modificabile in ⚙️.~Sprawdzać przy starcie, czy jest nowa wersja? Wysyłane jest wtedy zapytanie do GitHub. Można to zmienić w ⚙️.~시작할 때 새 버전이 있는지 확인할까요? GitHub에 요청을 보냅니다. ⚙️에서 변경할 수 있습니다.
maj_dispo~Version {v} disponible : ouvrir la page de téléchargement~Version {v} available: open the download page~Version {v} verfügbar: Download-Seite öffnen~Доступна версия {v}: открыть страницу загрузки~版本 {v} 可用：打开下载页面~バージョン {v} があります：ダウンロードページを開く~الإصدار {v} متاح: فتح صفحة التنزيل~Versión {v} disponible: abrir la página de descarga~Versão {v} disponível: abrir a página de download~Versione {v} disponibile: apri la pagina di download~Dostępna wersja {v}: otwórz stronę pobierania~버전 {v} 사용 가능: 다운로드 페이지 열기
maj_ouvrir~La version {v} est disponible. Ouvrir la page de téléchargement ?~Version {v} is available. Open the download page?~Version {v} ist verfügbar. Download-Seite öffnen?~Доступна версия {v}. Открыть страницу загрузки?~版本 {v} 可用。要打开下载页面吗？~バージョン {v} があります。ダウンロードページを開きますか？~الإصدار {v} متاح. هل تريد فتح صفحة التنزيل؟~La versión {v} está disponible. ¿Abrir la página de descarga?~A versão {v} está disponível. Abrir a página de download?~La versione {v} è disponibile. Aprire la pagina di download?~Wersja {v} jest dostępna. Otworzyć stronę pobierania?~버전 {v}을(를) 사용할 수 있습니다. 다운로드 페이지를 열까요?
maj_ajour~Vous avez la dernière version ({v}).~You have the latest version ({v}).~Sie haben die neueste Version ({v}).~У вас последняя версия ({v}).~当前已是最新版本（{v}）。~最新バージョンです（{v}）。~لديك أحدث إصدار ({v}).~Tiene la última versión ({v}).~Você tem a versão mais recente ({v}).~Hai l'ultima versione ({v}).~Masz najnowszą wersję ({v}).~최신 버전입니다({v}).
maj_erreur~Impossible de joindre GitHub pour le moment.~GitHub cannot be reached right now.~GitHub ist gerade nicht erreichbar.~Сейчас не удаётся связаться с GitHub.~暂时无法连接 GitHub。~現在 GitHub に接続できません。~يتعذّر الوصول إلى GitHub حاليًا.~No se puede contactar con GitHub en este momento.~Não foi possível acessar o GitHub agora.~Al momento non è possibile contattare GitHub.~Nie można teraz połączyć się z GitHub.~지금은 GitHub에 연결할 수 없습니다.
"""
for ligne in TABLE_12.strip().splitlines():
    cle, fr, en, *textes = ligne.split("~")
    NOUVEAUX[cle] = (fr, en)
    for code, texte in zip(CODES_3, textes):
        AUTRES[code][cle] = texte

# version 1.24 : composants Windows et codes d'arrêt
TABLE_13 = r"""
op_winsxs~Composants Windows~Windows components~Windows-Komponenten~Компоненты Windows~Windows 组件~Windows コンポーネント~مكونات Windows~Componentes de Windows~Componentes do Windows~Componenti di Windows~Składniki Windows~Windows 구성 요소
aide_winsxs~Supprime les anciennes versions de composants (WinSxS).~Removes old component versions (WinSxS).~Entfernt alte Komponentenversionen (WinSxS).~Удаляет старые версии компонентов (WinSxS).~删除旧版本组件 (WinSxS)。~古いコンポーネントを削除します (WinSxS)。~يزيل الإصدارات القديمة من المكونات (WinSxS).~Elimina versiones antiguas de componentes (WinSxS).~Remove versões antigas de componentes (WinSxS).~Rimuove le vecchie versioni dei componenti (WinSxS).~Usuwa stare wersje składników (WinSxS).~이전 버전의 구성 요소를 제거합니다 (WinSxS).
avis_winsxs~Ce nettoyage supprime les anciennes versions de composants remplacées par des mises à jour. Il peut être long. Ne l'interrompez pas et n'éteignez pas l'ordinateur.~This cleanup removes old component versions replaced by updates. It can take a long time. Do not interrupt it or turn off the computer.~Diese Bereinigung entfernt durch Updates ersetzte Komponentenversionen. Sie kann lange dauern. Nicht unterbrechen und den PC nicht ausschalten.~Очистка удаляет старые версии компонентов, заменённые обновлениями. Это может занять много времени. Не прерывайте и не выключайте компьютер.~此清理会删除已被更新替换的旧版本组件。耗时可能较长。请勿中断或关闭电脑。~更新で置き換えられた古いコンポーネントを削除します。時間がかかる場合があります。中断したり電源を切ったりしないでください。~يزيل هذا التنظيف الإصدارات القديمة التي استبدلتها التحديثات. قد يستغرق وقتًا طويلًا. لا تقاطعه ولا توقف تشغيل الكمبيوتر.~Esta limpieza elimina versiones de componentes sustituidas por actualizaciones. Puede tardar. No la interrumpa ni apague el equipo.~Esta limpeza remove versões de componentes substituídas por atualizações. Pode demorar. Não interrompa nem desligue o computador.~Questa pulizia rimuove le versioni dei componenti sostituite dagli aggiornamenti. Può richiedere molto tempo. Non interromperla e non spegnere il computer.~To czyszczenie usuwa wersje składników zastąpione przez aktualizacje. Może długo trwać. Nie przerywaj i nie wyłączaj komputera.~업데이트로 대체된 이전 구성 요소를 제거합니다. 오래 걸릴 수 있습니다. 중단하거나 컴퓨터를 끄지 마세요.
resetbase~Supprimer aussi la possibilité de désinstaller les mises à jour (/ResetBase)~Also remove the ability to uninstall updates (/ResetBase)~Auch die Deinstallation von Updates unmöglich machen (/ResetBase)~Также убрать возможность удаления обновлений (/ResetBase)~同时放弃卸载更新的功能 (/ResetBase)~更新のアンインストールもできなくする (/ResetBase)~إزالة إمكانية إلغاء تثبيت التحديثات أيضًا (/ResetBase)~Eliminar también la posibilidad de desinstalar actualizaciones (/ResetBase)~Remover também a possibilidade de desinstalar atualizações (/ResetBase)~Rimuovi anche la possibilità di disinstallare gli aggiornamenti (/ResetBase)~Usuń też możliwość odinstalowania aktualizacji (/ResetBase)~업데이트 제거 기능도 삭제 (/ResetBase)
avis_resetbase~Libère davantage d'espace, mais les mises à jour déjà installées ne pourront plus être désinstallées. Irréversible. À éviter si une mise à jour récente pose problème.~Frees more space, but updates already installed can no longer be uninstalled. Irreversible. Avoid it if a recent update is causing problems.~Schafft mehr Platz, aber bereits installierte Updates können nicht mehr deinstalliert werden. Nicht umkehrbar. Vermeiden, wenn ein neues Update Probleme macht.~Освобождает больше места, но уже установленные обновления нельзя будет удалить. Необратимо. Не используйте, если недавнее обновление вызывает проблемы.~可释放更多空间，但已安装的更新将无法卸载。此操作不可撤销。如果最近的更新有问题，请勿使用。~空き容量は増えますが、インストール済みの更新はアンインストールできなくなります。元に戻せません。最近の更新に問題がある場合は使わないでください。~يحرر مساحة أكبر، لكن لن يمكن إلغاء تثبيت التحديثات المثبتة. لا يمكن التراجع. تجنبه إذا كان تحديث حديث يسبب مشاكل.~Libera más espacio, pero las actualizaciones ya instaladas no podrán desinstalarse. Irreversible. Evítelo si una actualización reciente da problemas.~Libera mais espaço, mas as atualizações já instaladas não poderão ser desinstaladas. Irreversível. Evite se uma atualização recente causar problemas.~Libera più spazio, ma gli aggiornamenti già installati non potranno più essere disinstallati. Irreversibile. Da evitare se un aggiornamento recente dà problemi.~Zwalnia więcej miejsca, ale zainstalowanych aktualizacji nie da się już odinstalować. Nieodwracalne. Unikaj, jeśli niedawna aktualizacja sprawia kłopoty.~공간이 더 확보되지만 설치된 업데이트를 제거할 수 없게 됩니다. 되돌릴 수 없습니다. 최근 업데이트에 문제가 있으면 사용하지 마세요.
confirmer_resetbase~Confirmer /ResetBase ? Les mises à jour déjà installées deviendront définitives.~Confirm /ResetBase? Installed updates will become permanent.~/ResetBase bestätigen? Installierte Updates werden dauerhaft.~Подтвердить /ResetBase? Установленные обновления станут постоянными.~确认使用 /ResetBase？已安装的更新将永久保留。~/ResetBase を実行しますか？インストール済みの更新は削除できなくなります。~تأكيد /ResetBase؟ ستصبح التحديثات المثبتة دائمة.~¿Confirmar /ResetBase? Las actualizaciones instaladas serán permanentes.~Confirmar /ResetBase? As atualizações instaladas serão permanentes.~Confermare /ResetBase? Gli aggiornamenti installati diventeranno permanenti.~Potwierdzić /ResetBase? Zainstalowane aktualizacje staną się trwałe.~/ResetBase를 실행할까요? 설치된 업데이트는 영구적으로 유지됩니다.
winsxs_gain~Espace libéré (approximatif) : {taille}~Space freed (approximate): {taille}~Freigegebener Platz (ungefähr): {taille}~Освобождено (примерно): {taille}~释放空间（约）：{taille}~解放された容量（概算）：{taille}~المساحة المحررة (تقريبًا): {taille}~Espacio liberado (aproximado): {taille}~Espaço liberado (aproximado): {taille}~Spazio liberato (approssimativo): {taille}~Zwolnione miejsce (w przybliżeniu): {taille}~확보된 공간(대략): {taille}
piste_materiel~matériel : surchauffe, alimentation, surcadençage~hardware: overheating, power supply, overclocking~Hardware: Überhitzung, Netzteil, Übertaktung~оборудование: перегрев, питание, разгон~硬件：过热、电源、超频~ハードウェア：過熱、電源、オーバークロック~العتاد: سخونة زائدة، مزود الطاقة، كسر السرعة~hardware: sobrecalentamiento, alimentación, overclock~hardware: superaquecimento, fonte, overclock~hardware: surriscaldamento, alimentazione, overclock~sprzęt: przegrzewanie, zasilacz, podkręcanie~하드웨어: 과열, 전원, 오버클럭
piste_memoire~mémoire vive ou pilote : tester la RAM~RAM or driver: test the memory~RAM oder Treiber: Speicher testen~память или драйвер: проверьте ОЗУ~内存或驱动：请检测内存~メモリまたはドライバー：メモリを検査~الذاكرة أو برنامج التشغيل: اختبر الذاكرة~memoria o controlador: probar la RAM~memória ou driver: testar a RAM~memoria o driver: testare la RAM~pamięć lub sterownik: przetestuj RAM~메모리 또는 드라이버: RAM 검사
piste_disque~disque ou système de fichiers : vérifier la santé du disque~drive or file system: check drive health~Laufwerk oder Dateisystem: Zustand prüfen~диск или файловая система: проверьте диск~磁盘或文件系统：检查磁盘健康~ディスクまたはファイルシステム：状態を確認~القرص أو نظام الملفات: افحص سلامة القرص~disco o sistema de archivos: revisar el estado del disco~disco ou sistema de arquivos: verificar o disco~disco o file system: controllare il disco~dysk lub system plików: sprawdź stan dysku~디스크 또는 파일 시스템: 디스크 상태 확인
piste_graphique~carte graphique ou son pilote : mettre le pilote à jour~graphics card or driver: update the driver~Grafikkarte oder Treiber: Treiber aktualisieren~видеокарта или драйвер: обновите драйвер~显卡或驱动：更新驱动~グラフィックカードまたはドライバー：更新を~بطاقة الرسومات أو تعريفها: حدّث التعريف~tarjeta gráfica o controlador: actualizar el controlador~placa de vídeo ou driver: atualizar o driver~scheda grafica o driver: aggiornare il driver~karta graficzna lub sterownik: zaktualizuj sterownik~그래픽 카드 또는 드라이버: 드라이버 업데이트
piste_pilote~probablement un pilote : mettre à jour les pilotes récents~probably a driver: update recent drivers~vermutlich ein Treiber: Treiber aktualisieren~вероятно драйвер: обновите драйверы~可能是驱动问题：更新近期驱动~ドライバーが原因の可能性：更新を~على الأرجح برنامج تشغيل: حدّث التعريفات~probablemente un controlador: actualizar controladores~provavelmente um driver: atualizar drivers~probabilmente un driver: aggiornare i driver~prawdopodobnie sterownik: zaktualizuj sterowniki~드라이버 문제 가능성: 드라이버 업데이트
piste_systeme~système Windows : lancer DISM et SFC, vérifier le disque~Windows system: run DISM and SFC, check the drive~Windows-System: DISM und SFC ausführen, Laufwerk prüfen~система Windows: запустите DISM и SFC, проверьте диск~Windows 系统：运行 DISM 和 SFC，检查磁盘~Windows システム：DISM と SFC を実行、ディスク確認~نظام Windows: شغّل DISM وSFC وافحص القرص~sistema Windows: ejecutar DISM y SFC, revisar el disco~sistema Windows: executar DISM e SFC, verificar o disco~sistema Windows: eseguire DISM e SFC, controllare il disco~system Windows: uruchom DISM i SFC, sprawdź dysk~Windows 시스템: DISM과 SFC 실행, 디스크 확인
piste_inconnu~code à rechercher sur le site de Microsoft~look up this code on Microsoft's website~Code auf der Microsoft-Website nachschlagen~найдите этот код на сайте Microsoft~请在微软网站查询此代码~Microsoft のサイトでこのコードを検索~ابحث عن هذا الرمز في موقع Microsoft~buscar este código en el sitio de Microsoft~procurar este código no site da Microsoft~cercare questo codice sul sito Microsoft~wyszukaj ten kod w witrynie Microsoft~Microsoft 웹사이트에서 코드를 검색
"""
for ligne in TABLE_13.strip().splitlines():
    cle, fr, en, *textes = ligne.split("~")
    NOUVEAUX[cle] = (fr, en)
    for code, texte in zip(CODES_3, textes):
        AUTRES[code][cle] = texte

# version 1.25 : export et import des réglages
TABLE_14 = r"""
exporter~Exporter les réglages…~Export settings…~Einstellungen exportieren…~Экспорт настроек…~导出设置…~設定をエクスポート…~تصدير الإعدادات…~Exportar ajustes…~Exportar configurações…~Esporta impostazioni…~Eksportuj ustawienia…~설정 내보내기…
importer~Importer les réglages…~Import settings…~Einstellungen importieren…~Импорт настроек…~导入设置…~設定をインポート…~استيراد الإعدادات…~Importar ajustes…~Importar configurações…~Importa impostazioni…~Importuj ustawienia…~설정 가져오기…
export_ok~Réglages exportés : {chemin}~Settings exported: {chemin}~Einstellungen exportiert: {chemin}~Настройки сохранены: {chemin}~设置已导出：{chemin}~設定をエクスポートしました：{chemin}~تم تصدير الإعدادات: {chemin}~Ajustes exportados: {chemin}~Configurações exportadas: {chemin}~Impostazioni esportate: {chemin}~Wyeksportowano ustawienia: {chemin}~설정을 내보냈습니다: {chemin}
import_confirmer~Remplacer les réglages actuels par ceux du fichier ?~Replace the current settings with those in the file?~Aktuelle Einstellungen durch die aus der Datei ersetzen?~Заменить текущие настройки настройками из файла?~用文件中的设置替换当前设置？~現在の設定をファイルの内容に置き換えますか？~هل تريد استبدال الإعدادات الحالية بإعدادات الملف؟~¿Sustituir los ajustes actuales por los del archivo?~Substituir as configurações atuais pelas do arquivo?~Sostituire le impostazioni attuali con quelle del file?~Zastąpić bieżące ustawienia ustawieniami z pliku?~현재 설정을 파일의 설정으로 바꿀까요?
import_ok~Réglages importés : {n}~Settings imported: {n}~Importierte Einstellungen: {n}~Импортировано настроек: {n}~已导入设置：{n}~インポートした設定：{n}~الإعدادات المستوردة: {n}~Ajustes importados: {n}~Configurações importadas: {n}~Impostazioni importate: {n}~Zaimportowane ustawienia: {n}~가져온 설정: {n}
import_erreur~Ce fichier n'est pas un fichier de réglages valide.~This file is not a valid settings file.~Diese Datei ist keine gültige Einstellungsdatei.~Это не файл настроек.~此文件不是有效的设置文件。~有効な設定ファイルではありません。~هذا الملف ليس ملف إعدادات صالحًا.~Este archivo no es un archivo de ajustes válido.~Este arquivo não é um arquivo de configurações válido.~Questo file non è un file di impostazioni valido.~To nie jest prawidłowy plik ustawień.~올바른 설정 파일이 아닙니다.
"""
for ligne in TABLE_14.strip().splitlines():
    cle, fr, en, *textes = ligne.split("~")
    NOUVEAUX[cle] = (fr, en)
    for code, texte in zip(CODES_3, textes):
        AUTRES[code][cle] = texte

# version 1.27 : niveaux de gravité
TABLE_15 = r"""
grav_3~Critique : sauvegardez vos données sans attendre.~Critical: back up your data now.~Kritisch: Sichern Sie jetzt Ihre Daten.~Критично: немедленно сделайте резервную копию.~严重：请立即备份数据。~重大：すぐにデータをバックアップしてください。~حرج: انسخ بياناتك احتياطيًا الآن.~Crítico: haga una copia de seguridad ahora.~Crítico: faça um backup agora.~Critico: esegui subito un backup dei dati.~Krytyczne: natychmiast wykonaj kopię zapasową.~심각: 지금 데이터를 백업하세요.
grav_2~À surveiller : vérifiez et suivez l'évolution.~Keep an eye on it: check and see whether it recurs.~Beobachten: prüfen und Entwicklung verfolgen.~Требует внимания: проверьте и следите за изменениями.~需关注：请检查并观察是否再次出现。~要注意：確認して経過を見てください。~يحتاج إلى متابعة: تحقق وراقب تكراره.~Vigilar: compruebe y observe si se repite.~Atenção: verifique e acompanhe se volta a ocorrer.~Da tenere d'occhio: controlla se si ripresenta.~Do obserwacji: sprawdź i śledź, czy się powtarza.~주의: 확인하고 재발 여부를 지켜보세요.
"""
for ligne in TABLE_15.strip().splitlines():
    cle, fr, en, *textes = ligne.split("~")
    NOUVEAUX[cle] = (fr, en)
    for code, texte in zip(CODES_3, textes):
        AUTRES[code][cle] = texte

# version 1.28 : résultats de SFC, codes de winget, éléments non lus
TABLE_16 = r"""
sfc_ok~✅ Aucun fichier système endommagé.~✅ No damaged system files.~✅ Keine beschädigten Systemdateien.~✅ Повреждённых системных файлов нет.~✅ 未发现损坏的系统文件。~✅ 破損したシステムファイルはありません。~✅ لا توجد ملفات نظام تالفة.~✅ No hay archivos del sistema dañados.~✅ Nenhum arquivo de sistema danificado.~✅ Nessun file di sistema danneggiato.~✅ Brak uszkodzonych plików systemowych.~✅ 손상된 시스템 파일이 없습니다.
sfc_repare~🔵 Fichiers endommagés réparés. Redémarrez le PC.~🔵 Damaged files repaired. Restart your PC.~🔵 Beschädigte Dateien repariert. Starten Sie den PC neu.~🔵 Повреждённые файлы восстановлены. Перезагрузите ПК.~🔵 已修复损坏的文件。请重启电脑。~🔵 破損ファイルを修復しました。PCを再起動してください。~🔵 تم إصلاح الملفات التالفة. أعد تشغيل الكمبيوتر.~🔵 Archivos dañados reparados. Reinicie el PC.~🔵 Arquivos danificados reparados. Reinicie o PC.~🔵 File danneggiati riparati. Riavvia il PC.~🔵 Naprawiono uszkodzone pliki. Uruchom ponownie komputer.~🔵 손상된 파일을 복구했습니다. PC를 다시 시작하세요.
sfc_non_repare~🟠 Certains fichiers n'ont pas pu être réparés. Lancez DISM, puis SFC à nouveau.~🟠 Some files could not be repaired. Run DISM, then SFC again.~🟠 Einige Dateien konnten nicht repariert werden. Führen Sie DISM und dann erneut SFC aus.~🟠 Некоторые файлы не удалось восстановить. Запустите DISM, затем снова SFC.~🟠 部分文件无法修复。请先运行 DISM，然后再次运行 SFC。~🟠 一部のファイルを修復できませんでした。DISMを実行してから、もう一度SFCを実行してください。~🟠 تعذر إصلاح بعض الملفات. شغّل DISM ثم SFC مرة أخرى.~🟠 No se pudieron reparar algunos archivos. Ejecute DISM y después SFC de nuevo.~🟠 Alguns arquivos não puderam ser reparados. Execute o DISM e depois o SFC novamente.~🟠 Impossibile riparare alcuni file. Esegui DISM, poi di nuovo SFC.~🟠 Nie udało się naprawić niektórych plików. Uruchom DISM, a potem ponownie SFC.~🟠 일부 파일을 복구하지 못했습니다. DISM을 실행한 다음 SFC를 다시 실행하세요.
sfc_attente~🔵 Une réparation attend un redémarrage. Redémarrez, puis relancez SFC.~🔵 A repair is waiting for a restart. Restart, then run SFC again.~🔵 Eine Reparatur wartet auf einen Neustart. Neu starten und SFC erneut ausführen.~🔵 Восстановление ожидает перезагрузки. Перезагрузите и снова запустите SFC.~🔵 有修复任务等待重启。请重启后再次运行 SFC。~🔵 修復が再起動を待っています。再起動してからSFCを再実行してください。~🔵 هناك إصلاح ينتظر إعادة التشغيل. أعد التشغيل ثم شغّل SFC مجددًا.~🔵 Hay una reparación pendiente de reinicio. Reinicie y vuelva a ejecutar SFC.~🔵 Há um reparo aguardando reinicialização. Reinicie e execute o SFC novamente.~🔵 Una riparazione attende il riavvio. Riavvia, poi esegui di nuovo SFC.~🔵 Naprawa czeka na ponowne uruchomienie. Uruchom ponownie, a potem SFC.~🔵 다시 시작을 기다리는 복구 작업이 있습니다. 다시 시작한 후 SFC를 실행하세요.
sfc_impossible~🟠 SFC n'a pas pu effectuer la vérification. Redémarrez, puis réessayez. Si le problème persiste, lancez SFC en mode sans échec.~🟠 SFC could not perform the check. Restart, then try again. If the problem persists, run SFC in Safe Mode.~🟠 SFC konnte die Prüfung nicht durchführen. Neu starten und erneut versuchen. Wenn das Problem weiterhin besteht, führen Sie SFC im abgesicherten Modus aus.~🟠 SFC не смог выполнить проверку. Перезагрузите и повторите. Если проблема не исчезнет, запустите SFC в безопасном режиме.~🟠 SFC 无法完成检查。请重启后重试。如果问题仍然存在，请在安全模式下运行 SFC。~🟠 SFCは確認を実行できませんでした。再起動してやり直してください。問題が解決しない場合は、セーフモードで SFC を実行してください。~🟠 تعذر على SFC إجراء الفحص. أعد التشغيل ثم حاول مجددًا. إذا استمرت المشكلة، شغّل SFC في الوضع الآمن.~🟠 SFC no pudo realizar la comprobación. Reinicie e inténtelo de nuevo. Si el problema persiste, ejecute SFC en modo seguro.~🟠 O SFC não conseguiu fazer a verificação. Reinicie e tente novamente. Se o problema persistir, execute o SFC no modo de segurança.~🟠 SFC non è riuscito a eseguire la verifica. Riavvia e riprova. Se il problema persiste, esegui SFC in modalità provvisoria.~🟠 SFC nie mógł wykonać sprawdzenia. Uruchom ponownie i spróbuj jeszcze raz. Jeśli problem nie ustąpi, uruchom SFC w trybie awaryjnym.~🟠 SFC가 검사를 수행하지 못했습니다. 다시 시작한 후 다시 시도하세요. 문제가 계속되면 안전 모드에서 SFC를 실행하세요.
sfc_inconnu~⚠️ Résultat non reconnu : lisez la réponse de SFC ci-dessous.~⚠️ Unrecognised result: read the SFC output below.~⚠️ Ergebnis nicht erkannt: Lesen Sie die SFC-Ausgabe unten.~⚠️ Результат не распознан: см. ответ SFC ниже.~⚠️ 无法识别结果：请查看下面的 SFC 输出。~⚠️ 結果を判別できません。下のSFCの出力を確認してください。~⚠️ نتيجة غير معروفة: اقرأ ناتج SFC أدناه.~⚠️ Resultado no reconocido: lea la salida de SFC abajo.~⚠️ Resultado não reconhecido: leia a saída do SFC abaixo.~⚠️ Risultato non riconosciuto: leggi l'output di SFC qui sotto.~⚠️ Nierozpoznany wynik: przeczytaj odpowiedź SFC poniżej.~⚠️ 결과를 인식할 수 없습니다. 아래 SFC 출력을 확인하세요.
maj_illisible~Le tableau de Winget n'a pas été reconnu. Voici sa réponse :~The Winget table was not recognised. Here is its output:~Die Winget-Tabelle wurde nicht erkannt. Hier die Ausgabe:~Таблица Winget не распознана. Вот его ответ:~无法识别 Winget 表格。其输出如下：~Wingetの表を認識できませんでした。出力は次のとおりです：~لم يتم التعرف على جدول Winget. هذا ناتجه:~No se reconoció la tabla de Winget. Esta es su salida:~A tabela do Winget não foi reconhecida. Veja a saída:~La tabella di Winget non è stata riconosciuta. Ecco il suo output:~Nie rozpoznano tabeli Winget. Oto jego odpowiedź:~Winget 표를 인식하지 못했습니다. 출력 내용:
maj_inconnues~🔵 Logiciels à version indéterminée, non listés par Winget : {n}~🔵 Apps with an unknown version, not listed by Winget: {n}~🔵 Programme mit unbekannter Version, von Winget nicht aufgeführt: {n}~🔵 Программы с неизвестной версией, не показанные Winget: {n}~🔵 版本无法确定、Winget 未列出的软件：{n}~🔵 バージョン不明のためWingetに表示されないアプリ：{n}~🔵 برامج بإصدار غير معروف لا يعرضها Winget: {n}~🔵 Programas de versión desconocida no listados por Winget: {n}~🔵 Programas com versão desconhecida, não listados pelo Winget: {n}~🔵 Programmi con versione sconosciuta, non elencati da Winget: {n}~🔵 Programy o nieznanej wersji, niewymienione przez Winget: {n}~🔵 버전을 알 수 없어 Winget에 표시되지 않는 앱: {n}
maj_verifier~{nom} : n'est plus proposé par Winget, probablement mis à jour (à vérifier).~{nom}: no longer offered by Winget, probably updated (please check).~{nom}: wird von Winget nicht mehr angeboten, vermutlich aktualisiert (bitte prüfen).~{nom}: Winget больше не предлагает обновление, вероятно установлено (проверьте).~{nom}：Winget 不再提示更新，可能已更新（请确认）。~{nom}: Wingetに表示されなくなりました。更新された可能性があります（要確認）。~{nom}: لم يعد Winget يعرضه، ربما تم تحديثه (يرجى التحقق).~{nom}: Winget ya no lo ofrece, probablemente actualizado (compruébelo).~{nom}: o Winget não o oferece mais, provavelmente atualizado (verifique).~{nom}: non più proposto da Winget, probabilmente aggiornato (da verificare).~{nom}: Winget już go nie proponuje, prawdopodobnie zaktualizowany (sprawdź).~{nom}: Winget에서 더 이상 제안하지 않아 업데이트된 것으로 보입니다(확인 필요).
conseil_redemarrer~Redémarrez le PC, puis relancez la mise à jour.~Restart your PC, then run the update again.~Starten Sie den PC neu und wiederholen Sie das Update.~Перезагрузите ПК и повторите обновление.~请重启电脑后重新更新。~PCを再起動してから、もう一度更新してください。~أعد تشغيل الكمبيوتر ثم أعد التحديث.~Reinicie el PC y vuelva a actualizar.~Reinicie o PC e atualize novamente.~Riavvia il PC, poi ripeti l'aggiornamento.~Uruchom ponownie komputer i powtórz aktualizację.~PC를 다시 시작한 후 업데이트를 다시 실행하세요.
conseil_fermer~Fermez l'application, puis relancez la mise à jour.~Close the application, then run the update again.~Schließen Sie die Anwendung und wiederholen Sie das Update.~Закройте приложение и повторите обновление.~请关闭该应用后重新更新。~アプリを閉じてから、もう一度更新してください。~أغلق التطبيق ثم أعد التحديث.~Cierre la aplicación y vuelva a actualizar.~Feche o aplicativo e atualize novamente.~Chiudi l'applicazione, poi ripeti l'aggiornamento.~Zamknij aplikację i powtórz aktualizację.~앱을 닫은 후 업데이트를 다시 실행하세요.
conseil_en_cours~Une autre installation est en cours : réessayez ensuite.~Another installation is in progress: try again afterwards.~Eine andere Installation läuft: Versuchen Sie es danach erneut.~Идёт другая установка: повторите позже.~另一个安装正在进行：请稍后重试。~別のインストールが実行中です。終了後にやり直してください。~هناك تثبيت آخر قيد التنفيذ: حاول بعد انتهائه.~Hay otra instalación en curso: inténtelo después.~Há outra instalação em andamento: tente depois.~È in corso un'altra installazione: riprova dopo.~Trwa inna instalacja: spróbuj po jej zakończeniu.~다른 설치가 진행 중입니다. 끝난 후 다시 시도하세요.
conseil_disque~Espace disque insuffisant : libérez de la place.~Not enough disk space: free some up.~Nicht genug Speicherplatz: Geben Sie Platz frei.~Недостаточно места на диске: освободите его.~磁盘空间不足：请释放空间。~ディスクの空き容量が不足しています。空きを増やしてください。~مساحة القرص غير كافية: حرّر بعض المساحة.~Espacio en disco insuficiente: libere espacio.~Espaço em disco insuficiente: libere espaço.~Spazio su disco insufficiente: libera spazio.~Za mało miejsca na dysku: zwolnij je.~디스크 공간이 부족합니다. 공간을 확보하세요.
space_refus~Dossiers ou fichiers inaccessibles, non comptés : {n}~Inaccessible folders or files, not counted: {n}~Nicht zugängliche Ordner oder Dateien, nicht mitgezählt: {n}~Недоступные папки или файлы, не учтены: {n}~无法访问、未计入的文件夹或文件：{n}~アクセスできず集計されていないフォルダーやファイル：{n}~مجلدات أو ملفات يتعذر الوصول إليها ولم تُحتسب: {n}~Carpetas o archivos inaccesibles, no contados: {n}~Pastas ou arquivos inacessíveis, não contados: {n}~Cartelle o file inaccessibili, non conteggiati: {n}~Niedostępne foldery lub pliki, niepoliczone: {n}~접근할 수 없어 계산하지 않은 폴더 또는 파일: {n}
space_partiel~Analyse partielle, erreurs de lecture : {n}~Partial scan, read errors: {n}~Unvollständige Analyse, Lesefehler: {n}~Анализ неполный, ошибок чтения: {n}~扫描不完整，读取错误：{n}~一部のみ分析しました。読み取りエラー：{n}~فحص جزئي، أخطاء القراءة: {n}~Análisis parcial, errores de lectura: {n}~Análise parcial, erros de leitura: {n}~Analisi parziale, errori di lettura: {n}~Analiza częściowa, błędy odczytu: {n}~일부만 분석함, 읽기 오류: {n}
"""
for ligne in TABLE_16.strip().splitlines():
    cle, fr, en, *textes = ligne.split("~")
    NOUVEAUX[cle] = (fr, en)
    for code, texte in zip(CODES_3, textes):
        AUTRES[code][cle] = texte

# version 1.29 : tableau de bord compact
TABLE_17 = r"""
past_disques~Disques~Disks~Datenträger~Диски~磁盘~ディスク~الأقراص~Discos~Discos~Dischi~Dyski~디스크
past_libre~Espace libre~Free space~Freier Speicher~Свободно~可用空间~空き容量~المساحة المتاحة~Espacio libre~Espaço livre~Spazio libero~Wolne miejsce~여유 공간
past_erreurs~Erreurs Windows~Windows errors~Windows-Fehler~Ошибки Windows~Windows 错误~Windowsのエラー~أخطاء Windows~Errores de Windows~Erros do Windows~Errori di Windows~Błędy Windows~Windows 오류
past_pilotes~Pilotes~Drivers~Treiber~Драйверы~驱动程序~ドライバー~برامج التشغيل~Controladores~Drivers~Driver~Sterowniki~드라이버
past_ok~Aucun problème~No problem~Keine Probleme~Проблем нет~无问题~問題なし~لا مشاكل~Sin problemas~Sem problemas~Nessun problema~Brak problemów~문제 없음
past_verifier~{n} à vérifier~{n} to check~{n} zu prüfen~Проверить: {n}~{n} 项待检查~要確認：{n}~للفحص: {n}~{n} por revisar~{n} a verificar~{n} da controllare~Do sprawdzenia: {n}~확인 필요: {n}
past_non~Non vérifié~Not checked~Nicht geprüft~Не проверено~未检查~未確認~لم يُفحص~Sin comprobar~Não verificado~Non verificato~Nie sprawdzono~확인 안 함
past_aide~Cliquer pour analyser~Click to check~Zum Prüfen klicken~Нажмите для проверки~点击进行检查~クリックして確認~انقر للفحص~Clic para comprobar~Clique para verificar~Clicca per controllare~Kliknij, aby sprawdzić~클릭하여 검사
past_periode~7 derniers jours~Last 7 days~Letzte 7 Tage~За последние 7 дней~最近 7 天~過去7日間~آخر 7 أيام~Últimos 7 días~Últimos 7 dias~Ultimi 7 giorni~Ostatnie 7 dni~최근 7일
"""
for ligne in TABLE_17.strip().splitlines():
    cle, fr, en, *textes = ligne.split("~")
    NOUVEAUX[cle] = (fr, en)
    for code, texte in zip(CODES_3, textes):
        AUTRES[code][cle] = texte

# version 1.29.1 : mise à jour sans sélection
TABLE_18 = r"""
maj_sans_selection~Aucune mise à jour sélectionnée. Mises à jour toujours disponibles : {n}~No update selected. Updates still available: {n}~Kein Update ausgewählt. Noch verfügbare Updates: {n}~Обновления не выбраны. Всё ещё доступно: {n}~未选择任何更新。仍可用的更新：{n}~更新が選択されていません。利用可能な更新：{n}~لم يتم تحديد أي تحديث. التحديثات المتاحة: {n}~Ninguna actualización seleccionada. Actualizaciones disponibles: {n}~Nenhuma atualização selecionada. Atualizações disponíveis: {n}~Nessun aggiornamento selezionato. Aggiornamenti disponibili: {n}~Nie wybrano aktualizacji. Nadal dostępne: {n}~선택한 업데이트가 없습니다. 남은 업데이트: {n}
"""
for ligne in TABLE_18.strip().splitlines():
    cle, fr, en, *textes = ligne.split("~")
    NOUVEAUX[cle] = (fr, en)
    for code, texte in zip(CODES_3, textes):
        AUTRES[code][cle] = texte

# version 1.29.2 : journal sans texte brut
TABLE_19 = r"""
dns_ok~Cache DNS vidé.~DNS cache flushed.~DNS-Cache geleert.~Кэш DNS очищен.~DNS 缓存已清除。~DNSキャッシュを消去しました。~تم مسح ذاكرة DNS المؤقتة.~Caché DNS vaciada.~Cache DNS limpo.~Cache DNS svuotata.~Wyczyszczono pamięć podręczną DNS.~DNS 캐시를 비웠습니다.
conseil_editeur~Winget ne peut pas le mettre à jour : utilisez l'outil de mise à jour de l'éditeur.~Winget cannot update it: use the publisher's own updater.~Winget kann es nicht aktualisieren: Nutzen Sie den Updater des Herstellers.~Winget не может его обновить: используйте средство обновления издателя.~Winget 无法更新此软件：请使用发布者提供的更新方式。~Wingetでは更新できません。発行元の更新ツールを使ってください。~لا يستطيع Winget تحديثه: استخدم أداة التحديث الخاصة بالناشر.~Winget no puede actualizarlo: use el actualizador del editor.~O Winget não consegue atualizá-lo: use o atualizador do fabricante.~Winget non può aggiornarlo: usa lo strumento di aggiornamento dell'editore.~Winget nie może go zaktualizować: użyj aktualizatora wydawcy.~Winget으로는 업데이트할 수 없습니다. 게시자의 업데이트 도구를 사용하세요.
"""
for ligne in TABLE_19.strip().splitlines():
    cle, fr, en, *textes = ligne.split("~")
    NOUVEAUX[cle] = (fr, en)
    for code, texte in zip(CODES_3, textes):
        AUTRES[code][cle] = texte

# version 1.30 : DISM plus clair
TABLE_20 = r"""
dism_etape~DISM {etape} : terminé~DISM {etape}: done~DISM {etape}: abgeschlossen~DISM {etape}: завершено~DISM {etape}：已完成~DISM {etape}：完了~DISM {etape}: اكتمل~DISM {etape}: completado~DISM {etape}: concluído~DISM {etape}: completato~DISM {etape}: zakończono~DISM {etape}: 완료
dism_sain~Aucune corruption détectée : aucune réparation nécessaire.~No corruption detected: no repair needed.~Keine Beschädigung gefunden: Keine Reparatur nötig.~Повреждений не найдено: восстановление не требуется.~未检测到损坏，无需修复。~破損は検出されませんでした。修復は不要です。~لم يُكتشف أي تلف: لا حاجة إلى الإصلاح.~No se detectaron daños: no hace falta reparar.~Nenhum dano detetado: não é necessário reparar.~Nessun danno rilevato: non serve alcuna riparazione.~Nie wykryto uszkodzeń: naprawa nie jest potrzebna.~손상이 없어 복구가 필요하지 않습니다.
dism_reparation~Corruption détectée : réparation en cours.~Corruption detected: repairing.~Beschädigung gefunden: Reparatur läuft.~Найдены повреждения: выполняется восстановление.~检测到损坏，正在修复。~破損が検出されました。修復しています。~تم اكتشاف تلف: جارٍ الإصلاح.~Se detectaron daños: reparando.~Dano detetado: a reparar.~Danno rilevato: riparazione in corso.~Wykryto uszkodzenia: trwa naprawa.~손상이 발견되어 복구 중입니다.
dism_precaution~Résultat de l'analyse non reconnu : réparation lancée par précaution.~Scan result not recognised: repairing as a precaution.~Prüfergebnis nicht erkannt: Reparatur vorsorglich gestartet.~Результат проверки не распознан: восстановление запущено на всякий случай.~无法识别扫描结果，为保险起见执行修复。~スキャン結果を認識できないため、念のため修復します。~تعذر التعرف على نتيجة الفحص: يجري الإصلاح احتياطًا.~Resultado del análisis no reconocido: se repara por precaución.~Resultado da análise não reconhecido: a reparar por precaução.~Esito della scansione non riconosciuto: riparazione per precauzione.~Nie rozpoznano wyniku skanowania: naprawa na wszelki wypadek.~검사 결과를 인식할 수 없어 예방 차원에서 복구합니다.
dism_repare~Corruption réparée. Lancez SFC pour vérifier les fichiers système.~Corruption repaired. Run SFC to check the system files.~Beschädigung behoben. Führen Sie SFC aus, um die Systemdateien zu prüfen.~Повреждения устранены. Запустите SFC для проверки системных файлов.~损坏已修复。请运行 SFC 检查系统文件。~破損を修復しました。SFCでシステムファイルを確認してください。~تم إصلاح التلف. شغّل SFC لفحص ملفات النظام.~Daños reparados. Ejecute SFC para comprobar los archivos del sistema.~Danos reparados. Execute o SFC para verificar os ficheiros do sistema.~Danno riparato. Esegui SFC per controllare i file di sistema.~Uszkodzenia naprawione. Uruchom SFC, aby sprawdzić pliki systemowe.~손상이 복구되었습니다. SFC를 실행해 시스템 파일을 확인하세요.
dism_fini~Vérification et réparation terminées.~Check and repair completed.~Prüfung und Reparatur abgeschlossen.~Проверка и восстановление завершены.~检查和修复已完成。~確認と修復が完了しました。~اكتمل الفحص والإصلاح.~Comprobación y reparación completadas.~Verificação e reparação concluídas.~Controllo e riparazione completati.~Sprawdzanie i naprawa zakończone.~검사와 복구가 완료되었습니다.
dism_echec~DISM {etape} : cette étape a échoué.~DISM {etape}: this step failed.~DISM {etape}: Dieser Schritt ist fehlgeschlagen.~DISM {etape}: этап завершился ошибкой.~DISM {etape}：此步骤失败。~DISM {etape}：この手順は失敗しました。~DISM {etape}: فشلت هذه الخطوة.~DISM {etape}: este paso ha fallado.~DISM {etape}: este passo falhou.~DISM {etape}: questo passaggio non è riuscito.~DISM {etape}: ten etap się nie powiódł.~DISM {etape}: 이 단계가 실패했습니다.
dism_source~Fichiers de réparation introuvables. Vérifiez la connexion Internet et Windows Update, puis réessayez.~Repair files not found. Check your Internet connection and Windows Update, then try again.~Reparaturdateien nicht gefunden. Prüfen Sie die Internetverbindung und Windows Update und versuchen Sie es erneut.~Файлы восстановления не найдены. Проверьте подключение к Интернету и Центр обновления Windows, затем повторите.~找不到修复文件。请检查网络连接和 Windows 更新后重试。~修復ファイルが見つかりません。インターネット接続と Windows Update を確認して再試行してください。~لم يُعثر على ملفات الإصلاح. تحقق من الاتصال بالإنترنت ومن Windows Update ثم أعد المحاولة.~No se encontraron los archivos de reparación. Compruebe la conexión a Internet y Windows Update y vuelva a intentarlo.~Ficheiros de reparação não encontrados. Verifique a ligação à Internet e o Windows Update e tente novamente.~File di riparazione non trovati. Controlla la connessione Internet e Windows Update, poi riprova.~Nie znaleziono plików naprawczych. Sprawdź połączenie z Internetem i Windows Update, a potem spróbuj ponownie.~복구 파일을 찾을 수 없습니다. 인터넷 연결과 Windows 업데이트를 확인한 후 다시 시도하세요.
dism_telechargement~Téléchargement des fichiers de réparation impossible. Vérifiez la connexion Internet et le pare-feu.~Could not download the repair files. Check your Internet connection and firewall.~Reparaturdateien konnten nicht heruntergeladen werden. Prüfen Sie Internetverbindung und Firewall.~Не удалось скачать файлы восстановления. Проверьте подключение к Интернету и брандмауэр.~无法下载修复文件。请检查网络连接和防火墙。~修復ファイルをダウンロードできません。インターネット接続とファイアウォールを確認してください。~تعذر تنزيل ملفات الإصلاح. تحقق من الاتصال بالإنترنت ومن جدار الحماية.~No se pudieron descargar los archivos de reparación. Compruebe la conexión a Internet y el cortafuegos.~Não foi possível transferir os ficheiros de reparação. Verifique a ligação à Internet e a firewall.~Impossibile scaricare i file di riparazione. Controlla la connessione Internet e il firewall.~Nie udało się pobrać plików naprawczych. Sprawdź połączenie z Internetem i zaporę.~복구 파일을 다운로드할 수 없습니다. 인터넷 연결과 방화벽을 확인하세요.
dism_strategie~Une stratégie de groupe bloque la réparation. Sur un PC professionnel, contactez l'administrateur.~A Group Policy setting blocks the repair. On a work PC, contact your administrator.~Eine Gruppenrichtlinie blockiert die Reparatur. Wenden Sie sich bei einem Firmen-PC an den Administrator.~Восстановление блокирует групповая политика. На рабочем ПК обратитесь к администратору.~组策略阻止了修复。如果是工作电脑，请联系管理员。~グループポリシーにより修復がブロックされています。業務用PCの場合は管理者に連絡してください。~تمنع إحدى سياسات المجموعة الإصلاح. على كمبيوتر العمل، اتصل بالمسؤول.~Una directiva de grupo bloquea la reparación. En un PC de trabajo, contacte con el administrador.~Uma política de grupo bloqueia a reparação. Num PC de trabalho, contacte o administrador.~Un criterio di gruppo blocca la riparazione. Su un PC aziendale, contatta l'amministratore.~Zasady grupy blokują naprawę. Na komputerze służbowym skontaktuj się z administratorem.~그룹 정책이 복구를 차단합니다. 회사 PC라면 관리자에게 문의하세요.
dism_service~Un service de Windows s'est interrompu. Redémarrez le PC, puis relancez.~A Windows service stopped responding. Restart your PC, then run it again.~Ein Windows-Dienst wurde unterbrochen. Starten Sie den PC neu und versuchen Sie es erneut.~Служба Windows прервала работу. Перезагрузите ПК и повторите.~某个 Windows 服务中断。请重启电脑后重试。~Windows のサービスが中断しました。PCを再起動してもう一度実行してください。~توقفت إحدى خدمات Windows. أعد تشغيل الكمبيوتر ثم أعد المحاولة.~Un servicio de Windows se interrumpió. Reinicie el PC y vuelva a ejecutarlo.~Um serviço do Windows foi interrompido. Reinicie o PC e execute novamente.~Un servizio di Windows si è interrotto. Riavvia il PC e riprova.~Usługa systemu Windows została przerwana. Uruchom ponownie komputer i spróbuj jeszcze raz.~Windows 서비스가 중단되었습니다. PC를 다시 시작한 후 다시 실행하세요.
dism_corrompu~Un fichier ou un dossier est illisible. Lancez l'analyse CHKDSK.~A file or folder is unreadable. Run the CHKDSK scan.~Eine Datei oder ein Ordner ist nicht lesbar. Führen Sie die CHKDSK-Prüfung aus.~Файл или папка не читаются. Запустите проверку CHKDSK.~某个文件或文件夹无法读取。请运行 CHKDSK 扫描。~ファイルまたはフォルダーを読み取れません。CHKDSK スキャンを実行してください。~تعذرت قراءة ملف أو مجلد. شغّل فحص CHKDSK.~Un archivo o carpeta no se puede leer. Ejecute el análisis CHKDSK.~Um ficheiro ou pasta está ilegível. Execute a análise CHKDSK.~Un file o una cartella è illeggibile. Esegui la scansione CHKDSK.~Nie można odczytać pliku lub folderu. Uruchom skanowanie CHKDSK.~파일이나 폴더를 읽을 수 없습니다. CHKDSK 검사를 실행하세요.
dism_redemarrer~Une opération attend un redémarrage. Redémarrez le PC, puis relancez DISM.~An operation is waiting for a restart. Restart your PC, then run DISM again.~Ein Vorgang wartet auf einen Neustart. Starten Sie den PC neu und führen Sie DISM erneut aus.~Операция ожидает перезагрузки. Перезагрузите ПК и снова запустите DISM.~某项操作正在等待重启。请重启电脑后再运行 DISM。~再起動待ちの処理があります。PCを再起動してから DISM を再実行してください。~هناك عملية تنتظر إعادة التشغيل. أعد تشغيل الكمبيوتر ثم شغّل DISM مجددًا.~Una operación está esperando un reinicio. Reinicie el PC y vuelva a ejecutar DISM.~Há uma operação à espera de reinício. Reinicie o PC e execute o DISM novamente.~Un'operazione attende il riavvio. Riavvia il PC ed esegui di nuovo DISM.~Operacja czeka na ponowne uruchomienie. Uruchom ponownie komputer i włącz DISM jeszcze raz.~다시 시작을 기다리는 작업이 있습니다. PC를 다시 시작한 후 DISM을 다시 실행하세요.
dism_inconnue~Erreur non répertoriée. Message de DISM :~Unlisted error. Message from DISM:~Nicht erfasster Fehler. Meldung von DISM:~Ошибка без описания. Сообщение DISM:~未收录的错误。DISM 消息：~一覧にないエラーです。DISM のメッセージ:~خطأ غير مدرج. رسالة DISM:~Error no catalogado. Mensaje de DISM:~Erro não catalogado. Mensagem do DISM:~Errore non catalogato. Messaggio di DISM:~Błąd spoza listy. Komunikat DISM:~목록에 없는 오류입니다. DISM 메시지:
dism_code~Code : {code}~Code: {code}~Code: {code}~Код: {code}~代码：{code}~コード: {code}~الرمز: {code}~Código: {code}~Código: {code}~Codice: {code}~Kod: {code}~코드: {code}
"""
for ligne in TABLE_20.strip().splitlines():
    cle, fr, en, *textes = ligne.split("~")
    assert len(textes) == len(CODES_3), cle
    NOUVEAUX[cle] = (fr, en)
    for code, texte in zip(CODES_3, textes):
        AUTRES[code][cle] = texte

# version 1.30 : secteurs défectueux dans la santé des disques
TABLE_21 = r"""
disque_secteurs~      Secteurs défectueux : {n}  •  Secteurs instables : {i}~      Bad sectors: {n}  •  Unstable sectors: {i}~      Defekte Sektoren: {n}  •  Instabile Sektoren: {i}~      Повреждённые секторы: {n}  •  Нестабильные секторы: {i}~      坏扇区：{n}  •  不稳定扇区：{i}~      不良セクタ: {n}  •  不安定なセクタ: {i}~      القطاعات التالفة: {n}  •  القطاعات غير المستقرة: {i}~      Sectores defectuosos: {n}  •  Sectores inestables: {i}~      Setores defeituosos: {n}  •  Setores instáveis: {i}~      Settori danneggiati: {n}  •  Settori instabili: {i}~      Uszkodzone sektory: {n}  •  Niestabilne sektory: {i}~      불량 섹터: {n}  •  불안정 섹터: {i}
disque_media~      Erreurs de support (secteurs défectueux en NVMe) : {n}~      Media errors (NVMe bad sectors): {n}~      Medienfehler (defekte Sektoren bei NVMe): {n}~      Ошибки носителя (повреждённые секторы NVMe): {n}~      介质错误（NVMe 坏扇区）：{n}~      メディアエラー（NVMe の不良セクタ）: {n}~      أخطاء الوسائط (القطاعات التالفة في NVMe): {n}~      Errores de soporte (sectores defectuosos en NVMe): {n}~      Erros de mídia (setores defeituosos em NVMe): {n}~      Errori del supporto (settori danneggiati NVMe): {n}~      Błędy nośnika (uszkodzone sektory NVMe): {n}~      미디어 오류(NVMe 불량 섹터): {n}
"""
for ligne in TABLE_21.strip("\n").splitlines():
    cle, fr, en, *textes = ligne.split("~")
    assert len(textes) == len(CODES_3), cle
    NOUVEAUX[cle] = (fr, en)
    for code, texte in zip(CODES_3, textes):
        AUTRES[code][cle] = texte

# version 1.31
TABLE_22 = r"""
suppr_arret~Arrêt demandé : {n} fichier(s) non traité(s).~Stopped: {n} file(s) not processed.~Abgebrochen: {n} Datei(en) nicht bearbeitet.~Остановлено: не обработано файлов: {n}.~已停止：{n} 个文件未处理。~停止しました。未処理のファイル: {n}~تم الإيقاف: لم تُعالَج {n} من الملفات.~Detenido: {n} archivo(s) sin procesar.~Interrompido: {n} ficheiro(s) não processado(s).~Interrotto: {n} file non elaborati.~Zatrzymano: nieprzetworzone pliki: {n}.~중지됨: 처리하지 않은 파일 {n}개.
point_cree~Point de restauration créé.~Restore point created.~Wiederherstellungspunkt erstellt.~Точка восстановления создана.~已创建还原点。~復元ポイントを作成しました。~تم إنشاء نقطة الاستعادة.~Punto de restauración creado.~Ponto de restauro criado.~Punto di ripristino creato.~Utworzono punkt przywracania.~복원 지점을 만들었습니다.
point_existant~Windows n'a pas créé de nouveau point (par défaut, un seul toutes les 24 h).~Windows did not create a new restore point (by default, only one every 24 h).~Windows hat keinen neuen Punkt erstellt (standardmäßig nur einer alle 24 Std.).~Windows не создала новую точку (по умолчанию не чаще одной за 24 ч).~Windows 未创建新的还原点（默认每 24 小时仅一个）。~Windows は新しい復元ポイントを作成しませんでした（既定では24時間に1つ）。~لم ينشئ Windows نقطة جديدة (افتراضيًا نقطة واحدة كل 24 ساعة).~Windows no creó un punto nuevo (por defecto, solo uno cada 24 h).~O Windows não criou um novo ponto (por predefinição, apenas um a cada 24 h).~Windows non ha creato un nuovo punto (per impostazione predefinita, uno ogni 24 ore).~Windows nie utworzył nowego punktu (domyślnie tylko jeden na 24 godz.).~Windows가 새 복원 지점을 만들지 않았습니다(기본값: 24시간에 하나).
service_arrete~Le service {s} n'a pas pu être relancé : redémarrez Windows.~The {s} service could not be restarted: restart Windows.~Der Dienst {s} konnte nicht neu gestartet werden: Starten Sie Windows neu.~Не удалось перезапустить службу {s}: перезагрузите Windows.~无法重新启动服务 {s}：请重启 Windows。~サービス {s} を再開できませんでした。Windows を再起動してください。~تعذرت إعادة تشغيل الخدمة {s}: أعد تشغيل Windows.~No se pudo reiniciar el servicio {s}: reinicie Windows.~Não foi possível reiniciar o serviço {s}: reinicie o Windows.~Impossibile riavviare il servizio {s}: riavvia Windows.~Nie udało się ponownie uruchomić usługi {s}: uruchom ponownie system Windows.~{s} 서비스를 다시 시작하지 못했습니다. Windows를 다시 시작하세요.
winget_absent~Winget est introuvable sur ce PC. Installez « Programme d'installation d'application » depuis le Microsoft Store.~Winget was not found on this PC. Install “App Installer” from the Microsoft Store.~Winget wurde auf diesem PC nicht gefunden. Installieren Sie den „App-Installer“ aus dem Microsoft Store.~Winget не найден на этом ПК. Установите «Установщик приложений» из Microsoft Store.~此电脑上找不到 Winget。请从 Microsoft Store 安装“应用安装程序”。~このPCに Winget がありません。Microsoft Store から「アプリ インストーラー」をインストールしてください。~لم يُعثر على Winget في هذا الكمبيوتر. ثبّت «App Installer» من Microsoft Store.~No se encontró Winget en este PC. Instale «Instalador de aplicación» desde Microsoft Store.~O Winget não foi encontrado neste PC. Instale o “Instalador de Aplicativo” pela Microsoft Store.~Winget non è presente su questo PC. Installa «Programma di installazione app» dal Microsoft Store.~Nie znaleziono Winget na tym komputerze. Zainstaluj „Instalator aplikacji” z Microsoft Store.~이 PC에서 Winget을 찾을 수 없습니다. Microsoft Store에서 '앱 설치 관리자'를 설치하세요.
aide_dism~Vérifie l'image Windows et ne la répare que si nécessaire. Quelques minutes à 30 min.~Checks the Windows image and repairs it only if needed. A few minutes to 30 min.~Prüft das Windows-Abbild und repariert es nur bei Bedarf. Einige Minuten bis 30 Min.~Проверяет образ Windows и восстанавливает только при необходимости. От нескольких минут до 30.~检查 Windows 映像，仅在需要时修复。几分钟到 30 分钟。~Windows イメージを確認し、必要な場合のみ修復します。数分～30分。~يفحص صورة Windows ولا يصلحها إلا عند الحاجة. من بضع دقائق إلى 30 دقيقة.~Comprueba la imagen de Windows y la repara solo si hace falta. De unos minutos a 30 min.~Verifica a imagem do Windows e repara apenas se necessário. De alguns minutos a 30 min.~Controlla l'immagine di Windows e la ripara solo se necessario. Da pochi minuti a 30 min.~Sprawdza obraz systemu Windows i naprawia go tylko w razie potrzeby. Od kilku do 30 min.~Windows 이미지를 검사하고 필요할 때만 복구합니다. 몇 분에서 30분.
"""
for ligne in TABLE_22.strip().splitlines():
    cle, fr, en, *textes = ligne.split("~")
    assert len(textes) == len(CODES_3), cle
    NOUVEAUX[cle] = (fr, en)
    for code, texte in zip(CODES_3, textes):
        AUTRES[code][cle] = texte

# version 1.32
TABLE_23 = r"""
details~Détails~Details~Details~Подробности~详细信息~詳細~التفاصيل~Detalles~Detalhes~Dettagli~Szczegóły~자세히
ouvrir_dossier~Ouvrir le dossier~Open folder~Ordner öffnen~Открыть папку~打开文件夹~フォルダーを開く~فتح المجلد~Abrir carpeta~Abrir pasta~Apri cartella~Otwórz folder~폴더 열기
chercher_web~Rechercher sur le Web~Search the web~Im Web suchen~Искать в Интернете~在网上搜索~Web で検索~البحث على الويب~Buscar en la Web~Pesquisar na Web~Cerca sul Web~Szukaj w sieci~웹에서 검색
det_nom~Nom :~Name:~Name:~Имя:~名称：~名前：~الاسم:~Nombre:~Nome:~Nome:~Nazwa:~이름:
det_description~Description :~Description:~Beschreibung:~Описание:~说明：~説明：~الوصف:~Descripción:~Descrição:~Descrizione:~Opis:~설명:
det_produit~Description du fichier :~File description:~Dateibeschreibung:~Описание файла:~文件说明：~ファイルの説明：~وصف الملف:~Descripción del archivo:~Descrição do ficheiro:~Descrizione del file:~Opis pliku:~파일 설명:
det_editeur~Éditeur :~Publisher:~Herausgeber:~Издатель:~发布者：~発行元：~الناشر:~Editor:~Editor:~Autore:~Wydawca:~게시자:
det_signature~Signature numérique :~Digital signature:~Digitale Signatur:~Цифровая подпись:~数字签名：~デジタル署名：~التوقيع الرقمي:~Firma digital:~Assinatura digital:~Firma digitale:~Podpis cyfrowy:~디지털 서명:
sig_valide~Valide — {s}~Valid — {s}~Gültig — {s}~Действительна — {s}~有效 — {s}~有効 — {s}~صالح — {s}~Válida — {s}~Válida — {s}~Valida — {s}~Prawidłowy — {s}~유효 — {s}
sig_absente~Absente ou non valide~Missing or not valid~Fehlt oder ungültig~Отсутствует или недействительна~缺失或无效~なし、または無効~مفقود أو غير صالح~Ausente o no válida~Ausente ou inválida~Assente o non valida~Brak lub nieprawidłowy~없거나 유효하지 않음
det_source~Source :~Source:~Quelle:~Источник:~来源：~ソース：~المصدر:~Origen:~Origem:~Origine:~Źródło:~출처:
det_etat~État :~Status:~Status:~Состояние:~状态：~状態：~الحالة:~Estado:~Estado:~Stato:~Stan:~상태:
det_actif~Activé~Enabled~Aktiviert~Включено~已启用~有効~مفعّل~Activado~Ativado~Attivato~Włączony~사용
det_inactif~Désactivé~Disabled~Deaktiviert~Отключено~已禁用~無効~معطّل~Desactivado~Desativado~Disattivato~Wyłączony~사용 안 함
det_emplacement~Déclaré dans :~Declared in:~Eingetragen in:~Зарегистрировано в:~登记位置：~登録場所：~مسجّل في:~Declarado en:~Declarado em:~Dichiarato in:~Zarejestrowano w:~등록 위치:
det_composant~Composant Windows appelé :~Windows component called:~Aufgerufene Windows-Komponente:~Вызываемый компонент Windows:~调用的 Windows 组件：~呼び出される Windows コンポーネント：~مكوّن Windows المستدعى:~Componente de Windows llamado:~Componente do Windows chamado:~Componente di Windows richiamato:~Wywoływany składnik systemu Windows:~호출하는 Windows 구성 요소:
det_commande~Commande :~Command:~Befehl:~Команда:~命令：~コマンド：~الأمر:~Comando:~Comando:~Comando:~Polecenie:~명령:
det_bibliotheque~Bibliothèque du service :~Service library:~Dienstbibliothek:~Библиотека службы:~服务库：~サービスのライブラリ：~مكتبة الخدمة:~Biblioteca del servicio:~Biblioteca do serviço:~Libreria del servizio:~Biblioteka usługi:~서비스 라이브러리:
det_fichier~Fichier ou dossier :~File or folder:~Datei oder Ordner:~Файл или папка:~文件或文件夹：~ファイルまたはフォルダー：~الملف أو المجلد:~Archivo o carpeta:~Ficheiro ou pasta:~File o cartella:~Plik lub folder:~파일 또는 폴더:
det_introuvable~Introuvable~Not found~Nicht gefunden~Не найдено~未找到~見つかりません~غير موجود~No encontrado~Não encontrado~Non trovato~Nie znaleziono~찾을 수 없음
"""
for ligne in TABLE_23.strip().splitlines():
    cle, fr, en, *textes = ligne.split("~")
    assert len(textes) == len(CODES_3), cle
    NOUVEAUX[cle] = (fr, en)
    for code, texte in zip(CODES_3, textes):
        AUTRES[code][cle] = texte

# version 1.33
TABLE_24 = r"""
apercu_incomplet~Estimation incomplète : {n} élément(s) non lu(s).~Incomplete estimate: {n} item(s) could not be read.~Unvollständige Schätzung: {n} Element(e) nicht lesbar.~Неполная оценка: не прочитано объектов: {n}.~估算不完整：有 {n} 项无法读取。~見積もりは不完全です。読み取れなかった項目: {n}~تقدير غير مكتمل: تعذرت قراءة {n} من العناصر.~Estimación incompleta: {n} elemento(s) sin leer.~Estimativa incompleta: {n} item(ns) não lido(s).~Stima incompleta: {n} elementi non letti.~Niepełne oszacowanie: nieodczytane elementy: {n}.~추정치가 불완전함: 읽지 못한 항목 {n}개.
"""
for ligne in TABLE_24.strip().splitlines():
    cle, fr, en, *textes = ligne.split("~")
    assert len(textes) == len(CODES_3), cle
    NOUVEAUX[cle] = (fr, en)
    for code, texte in zip(CODES_3, textes):
        AUTRES[code][cle] = texte

# version 1.33.2
TABLE_25 = r"""
orph_vide~(commande vide)~(empty command)~(leerer Befehl)~(пустая команда)~（命令为空）~（コマンドが空）~(أمر فارغ)~(comando vacío)~(comando vazio)~(comando vuoto)~(puste polecenie)~(빈 명령)
"""
for ligne in TABLE_25.strip().splitlines():
    cle, fr, en, *textes = ligne.split("~")
    assert len(textes) == len(CODES_3), cle
    NOUVEAUX[cle] = (fr, en)
    for code, texte in zip(CODES_3, textes):
        AUTRES[code][cle] = texte

# version 1.34.1
TABLE_26 = r"""
conseil_overclocking~En cas d'overclocking (CPU, RAM y compris profil XMP/EXPO, GPU), revenez d'abord aux réglages d'origine : une instabilité peut provoquer des codes très variés.~If you overclock (CPU, RAM including an XMP/EXPO profile, GPU), go back to stock settings first: instability can cause very different codes.~Bei Übertaktung (CPU, RAM inkl. XMP/EXPO-Profil, GPU) zuerst zu den Standardwerten zurückkehren: Instabilität kann ganz unterschiedliche Codes auslösen.~При разгоне (CPU, ОЗУ, включая профиль XMP/EXPO, GPU) сначала верните заводские настройки: нестабильность вызывает самые разные коды.~如果进行了超频（CPU、内存（含 XMP/EXPO 配置）、GPU），请先恢复默认设置：不稳定可能引发各种不同的代码。~オーバークロック（CPU、XMP/EXPO プロファイルを含むメモリ、GPU）している場合は、まず標準設定に戻してください。不安定さは様々なコードの原因になります。~إذا كنت تستخدم كسر السرعة (المعالج، الذاكرة بما فيها ملف XMP/EXPO، بطاقة الرسومات) فارجع أولًا إلى الإعدادات الأصلية: عدم الاستقرار قد يسبب رموزًا شديدة التنوع.~Si hace overclocking (CPU, RAM incluido un perfil XMP/EXPO, GPU), vuelva primero a los ajustes de fábrica: la inestabilidad puede provocar códigos muy distintos.~Se fizer overclocking (CPU, RAM incluindo um perfil XMP/EXPO, GPU), volte primeiro às definições de origem: a instabilidade pode causar códigos muito variados.~Se fai overclock (CPU, RAM compreso un profilo XMP/EXPO, GPU), torna prima alle impostazioni di fabbrica: l'instabilità può causare codici molto diversi.~Jeśli podkręcasz sprzęt (CPU, RAM, w tym profil XMP/EXPO, GPU), najpierw przywróć ustawienia fabryczne: niestabilność może powodować bardzo różne kody.~오버클럭(CPU, XMP/EXPO 프로필을 포함한 RAM, GPU) 중이라면 먼저 기본 설정으로 되돌리세요. 불안정하면 매우 다양한 코드가 발생할 수 있습니다.
"""
for ligne in TABLE_26.strip().splitlines():
    cle, fr, en, *textes = ligne.split("~")
    assert len(textes) == len(CODES_3), cle
    NOUVEAUX[cle] = (fr, en)
    for code, texte in zip(CODES_3, textes):
        AUTRES[code][cle] = texte

# version 1.35
TABLE_27 = r"""
past_info~{n} pour information~{n} for information~{n} zur Info~Для сведения: {n}~{n} 项仅供参考~参考情報：{n}~للعلم: {n}~{n} a título informativo~{n} para informação~{n} a titolo informativo~{n} do wiadomości~참고 {n}건
disque_detail~{cible} : {details}~{cible}: {details}~{cible}: {details}~{cible}: {details}~{cible}：{details}~{cible}：{details}~{cible}: {details}~{cible}: {details}~{cible}: {details}~{cible}: {details}~{cible}: {details}~{cible}: {details}
disque_fois~{texte}, {n} fois~{texte}, {n} time(s)~{texte}, {n}-mal~{texte}, раз: {n}~{texte}，{n} 次~{texte}、{n} 回~{texte}، عدد المرات: {n}~{texte}, {n} vez/veces~{texte}, {n} vez(es)~{texte}, {n} volta/e~{texte}, liczba: {n}~{texte}, {n}회
disque_present~Disque {n}, actuellement {nom}~Disk {n}, currently {nom}~Datenträger {n}, derzeit {nom}~Диск {n}, сейчас {nom}~磁盘 {n}，当前为 {nom}~ディスク {n}、現在は {nom}~القرص {n}، حاليًا {nom}~Disco {n}, actualmente {nom}~Disco {n}, atualmente {nom}~Disco {n}, attualmente {nom}~Dysk {n}, obecnie {nom}~디스크 {n}, 현재 {nom}
disque_absent~Disque {n}, absent actuellement~Disk {n}, not present now~Datenträger {n}, derzeit nicht vorhanden~Диск {n}, сейчас отсутствует~磁盘 {n}，当前不存在~ディスク {n}、現在は未接続~القرص {n}، غير موجود حاليًا~Disco {n}, ausente actualmente~Disco {n}, ausente no momento~Disco {n}, attualmente assente~Dysk {n}, obecnie nieobecny~디스크 {n}, 현재 없음
disque_numero~Disque {n}~Disk {n}~Datenträger {n}~Диск {n}~磁盘 {n}~ディスク {n}~القرص {n}~Disco {n}~Disco {n}~Disco {n}~Dysk {n}~디스크 {n}
disque_inconnu~Disque non identifié~Unidentified disk~Unbekannter Datenträger~Неопознанный диск~无法识别的磁盘~特定できないディスク~قرص غير محدد~Disco sin identificar~Disco não identificado~Disco non identificato~Niezidentyfikowany dysk~식별되지 않은 디스크
disque_volume~Volume {lettre}~Volume {lettre}~Volume {lettre}~Том {lettre}~卷 {lettre}~ボリューム {lettre}~وحدة التخزين {lettre}~Volumen {lettre}~Volume {lettre}~Volume {lettre}~Wolumin {lettre}~볼륨 {lettre}
disque_volume_inconnu~Volume non identifié~Unidentified volume~Unbekanntes Volume~Неопознанный том~无法识别的卷~特定できないボリューム~وحدة تخزين غير محددة~Volumen sin identificar~Volume não identificado~Volume non identificato~Niezidentyfikowany wolumin~식별되지 않은 볼륨
disque_ev7~secteur défectueux (7)~bad block (7)~fehlerhafter Block (7)~повреждённый блок (7)~坏块 (7)~不良ブロック (7)~قطاع تالف (7)~bloque defectuoso (7)~bloco defeituoso (7)~blocco danneggiato (7)~uszkodzony blok (7)~불량 블록 (7)
disque_ev11~erreur de contrôleur (11)~controller error (11)~Controllerfehler (11)~ошибка контроллера (11)~控制器错误 (11)~コントローラー エラー (11)~خطأ في وحدة التحكم (11)~error de controlador (11)~erro de controlador (11)~errore del controller (11)~błąd kontrolera (11)~컨트롤러 오류 (11)
disque_ev51~erreur lors d'une opération de pagination (51)~error during a paging operation (51)~Fehler bei einem Auslagerungsvorgang (51)~ошибка при операции подкачки (51)~分页操作出错 (51)~ページング操作中のエラー (51)~خطأ أثناء عملية ترحيل الصفحات (51)~error en una operación de paginación (51)~erro numa operação de paginação (51)~errore durante il paging (51)~błąd podczas stronicowania (51)~페이징 작업 오류 (51)
disque_ev153~opération relancée (153)~operation retried (153)~Vorgang wiederholt (153)~операция повторена (153)~操作已重试 (153)~操作を再試行 (153)~أعيدت العملية (153)~operación reintentada (153)~operação repetida (153)~operazione ritentata (153)~operacja ponowiona (153)~작업 다시 시도 (153)
disque_ev154~échec matériel d'une opération (154)~operation failed due to a hardware error (154)~Vorgang wegen Hardwarefehler fehlgeschlagen (154)~сбой операции из-за оборудования (154)~硬件错误导致操作失败 (154)~ハードウェア エラーで操作失敗 (154)~فشلت العملية بسبب خطأ في العتاد (154)~operación fallida por error de hardware (154)~operação falhou por erro de hardware (154)~operazione fallita per errore hardware (154)~operacja nieudana z powodu błędu sprzętu (154)~하드웨어 오류로 작업 실패 (154)
disque_ev55~système de fichiers endommagé (55)~damaged file system (55)~beschädigtes Dateisystem (55)~повреждена файловая система (55)~文件系统已损坏 (55)~ファイル システムの破損 (55)~نظام ملفات تالف (55)~sistema de archivos dañado (55)~sistema de ficheiros danificado (55)~file system danneggiato (55)~uszkodzony system plików (55)~파일 시스템 손상 (55)
disque_conseil_secteur~Sauvegardez vos données sans attendre.~Back up your data now.~Sichern Sie jetzt Ihre Daten.~Немедленно сделайте копию данных.~请立即备份数据。~今すぐデータを保存してください。~انسخ بياناتك احتياطيًا الآن.~Haga una copia de seguridad ya.~Faça backup já.~Esegui subito un backup.~Natychmiast zrób kopię danych.~지금 데이터를 백업하세요.
disque_conseil_fichiers~Sauvegardez, puis lancez CHKDSK.~Back up, then run CHKDSK.~Daten sichern, dann CHKDSK ausführen.~Сделайте копию, затем запустите CHKDSK.~请先备份，再运行 CHKDSK。~バックアップ後に CHKDSK を実行してください。~انسخ بياناتك ثم شغّل CHKDSK.~Haga una copia y ejecute CHKDSK.~Faça backup e execute o CHKDSK.~Esegui un backup, poi CHKDSK.~Zrób kopię, potem uruchom CHKDSK.~백업한 뒤 CHKDSK를 실행하세요.
disque_conseil_absent~Clé USB retirée ? S'il s'agit d'un disque interne, sauvegardez vos données.~USB drive removed? If this is an internal disk, back up your data.~USB-Stick entfernt? Bei einer internen Festplatte: Daten sichern.~Извлекли флешку? Если это внутренний диск, сделайте копию данных.~拔掉了 U 盘？如果是内置磁盘，请备份数据。~USB メモリを外しましたか？内蔵ディスクならデータを保存してください。~هل أزلت ذاكرة USB؟ إن كان قرصًا داخليًا فانسخ بياناتك احتياطيًا.~¿Ha retirado una memoria USB? Si es un disco interno, haga una copia.~Removeu uma pen USB? Se for um disco interno, faça backup.~Hai rimosso una chiavetta USB? Se è un disco interno, esegui un backup.~Wyjęto pendrive? Jeśli to dysk wewnętrzny, zrób kopię danych.~USB를 제거했나요? 내장 디스크라면 데이터를 백업하세요.
disque_conseil_materiel~Sauvegardez vos données, puis surveillez.~Back up your data, then keep an eye on it.~Daten sichern und weiter beobachten.~Сделайте копию данных и наблюдайте.~请备份数据并持续观察。~データを保存し、様子を見てください。~انسخ بياناتك ثم راقب القرص.~Haga una copia y vigile el disco.~Faça backup e vigie o disco.~Esegui un backup e tienilo d'occhio.~Zrób kopię danych i obserwuj.~데이터를 백업하고 지켜보세요.
disque_conseil_surveiller~Vérifiez câble et alimentation, sauvegardez si cela se répète.~Check cable and power; back up if it happens again.~Kabel und Stromversorgung prüfen; bei Wiederholung sichern.~Проверьте кабель и питание; при повторении сделайте копию.~检查数据线和电源；如再次出现请备份。~ケーブルと電源を確認し、再発したら保存してください。~تحقق من الكابل والطاقة، وانسخ بياناتك إن تكرر الأمر.~Revise cable y alimentación; si se repite, haga una copia.~Verifique cabo e alimentação; se repetir, faça backup.~Controlla cavo e alimentazione; se si ripete, esegui un backup.~Sprawdź kabel i zasilanie; jeśli się powtórzy, zrób kopię.~케이블과 전원을 확인하고, 반복되면 백업하세요.
"""
for ligne in TABLE_27.strip().splitlines():
    cle, fr, en, *textes = ligne.split("~")
    assert len(textes) == len(CODES_3), cle
    NOUVEAUX[cle] = (fr, en)
    for code, texte in zip(CODES_3, textes):
        AUTRES[code][cle] = texte

# version 1.36
TABLE_28 = r"""
temp_redirige~Dossier temporaire redirigé par une jonction, non nettoyé : {d}~Temporary folder redirected by a junction, not cleaned: {d}~Temp-Ordner über eine Verknüpfung umgeleitet, nicht bereinigt: {d}~Временная папка перенаправлена точкой соединения, не очищена: {d}~临时文件夹已通过接合点重定向，未清理：{d}~一時フォルダーはジャンクションで転送されているため削除しませんでした: {d}~المجلد المؤقت معاد توجيهه عبر وصلة، لم يُنظَّف: {d}~Carpeta temporal redirigida mediante una unión, no se ha limpiado: {d}~Pasta temporária redirecionada por uma junção, não limpa: {d}~Cartella temporanea reindirizzata tramite giunzione, non pulita: {d}~Folder tymczasowy przekierowany przez złącze, nie wyczyszczono: {d}~임시 폴더가 정션으로 리디렉션되어 정리하지 않았습니다: {d}
"""
for ligne in TABLE_28.strip().splitlines():
    cle, fr, en, *textes = ligne.split("~")
    assert len(textes) == len(CODES_3), cle
    NOUVEAUX[cle] = (fr, en)
    for code, texte in zip(CODES_3, textes):
        AUTRES[code][cle] = texte

# version 1.37
TABLE_29 = r"""
suivi_cours~en cours…~in progress…~läuft…~выполняется…~进行中…~実行中…~قيد التنفيذ…~en curso…~em curso…~in corso…~w toku…~진행 중…
suivi_installation~installation…~installing…~Installation…~установка…~正在安装…~インストール中…~جارٍ التثبيت…~instalando…~a instalar…~installazione…~instalowanie…~설치 중…
suivi_preparation~préparation du téléchargement ({total})~preparing download ({total})~Download wird vorbereitet ({total})~подготовка загрузки ({total})~正在准备下载（{total}）~ダウンロードの準備中（{total}）~جارٍ تحضير التنزيل ({total})~preparando la descarga ({total})~a preparar a transferência ({total})~preparazione del download ({total})~przygotowywanie pobierania ({total})~다운로드 준비 중 ({total})
suivi_telechargement~téléchargement : {recu} / {total} ({pct} %)~downloading: {recu} / {total} ({pct}%)~Download: {recu} / {total} ({pct} %)~загрузка: {recu} / {total} ({pct} %)~正在下载：{recu} / {total}（{pct}%）~ダウンロード中: {recu} / {total}（{pct}%）~التنزيل: {recu} / {total} ({pct}%)~descargando: {recu} / {total} ({pct} %)~a transferir: {recu} / {total} ({pct} %)~download: {recu} / {total} ({pct}%)~pobieranie: {recu} / {total} ({pct}%)~다운로드 중: {recu} / {total} ({pct}%)
"""
for ligne in TABLE_29.strip().splitlines():
    cle, fr, en, *textes = ligne.split("~")
    assert len(textes) == len(CODES_3), cle
    NOUVEAUX[cle] = (fr, en)
    for code, texte in zip(CODES_3, textes):
        AUTRES[code][cle] = texte


# 1.37 : taille des téléchargements dans le choix des mises à jour
TABLE_30 = """
poids_inconnu~taille inconnue~unknown size~Größe unbekannt~размер неизвестен~大小未知~サイズ不明~الحجم غير معروف~tamaño desconocido~tamanho desconhecido~dimensione sconosciuta~rozmiar nieznany~크기 알 수 없음
poids_total~À télécharger pour les logiciels cochés : {taille}~To download for checked apps: {taille}~Download für ausgewählte Programme: {taille}~Загрузка для отмеченных программ: {taille}~已勾选软件的下载量：{taille}~選択したアプリのダウンロード量: {taille}~حجم التنزيل للبرامج المحددة: {taille}~Descarga de los programas marcados: {taille}~A transferir para os programas marcados: {taille}~Da scaricare per i programmi selezionati: {taille}~Do pobrania dla zaznaczonych programów: {taille}~선택한 앱의 다운로드 크기: {taille}
poids_calcul~(recherche des tailles…)~(checking sizes…)~(Größen werden ermittelt…)~(определение размеров…)~（正在查询大小…）~（サイズを確認中…）~(جارٍ التحقق من الأحجام…)~(consultando tamaños…)~(a verificar tamanhos…)~(verifica dimensioni…)~(sprawdzanie rozmiarów…)~(크기 확인 중…)
poids_non_compris~(sans compter {n} de taille inconnue)~(not counting {n} of unknown size)~(ohne {n} mit unbekannter Größe)~(без учёта программ неизвестного размера: {n})~（不含 {n} 个大小未知的软件）~（サイズ不明の {n} 件を除く）~(باستثناء {n} بحجم غير معروف)~(sin contar {n} de tamaño desconocido)~(sem contar {n} de tamanho desconhecido)~(esclusi {n} di dimensione sconosciuta)~(bez {n} o nieznanym rozmiarze)~(크기를 알 수 없는 {n}개 제외)
"""

for ligne in TABLE_30.strip().splitlines():
    cle, fr, en, *textes = ligne.split("~")
    assert len(textes) == len(CODES_3), cle
    NOUVEAUX[cle] = (fr, en)
    for code, texte in zip(CODES_3, textes):
        AUTRES[code][cle] = texte


# 1.38 : activation de la protection du système
TABLE_31 = """
activer_protection~La protection du système est désactivée : aucun point de restauration ne peut être créé. L'activer sur le disque de Windows et créer le point ? Windows y réservera de l'espace.~System protection is off, so no restore point can be created. Turn it on for the Windows drive and create the point? Windows will reserve some disk space.~Der Computerschutz ist deaktiviert, daher kann kein Wiederherstellungspunkt erstellt werden. Für das Windows-Laufwerk aktivieren und den Punkt erstellen? Windows reserviert dafür Speicherplatz.~Защита системы отключена, поэтому создать точку восстановления нельзя. Включить её для диска Windows и создать точку? Windows зарезервирует место на диске.~系统保护已关闭，无法创建还原点。要为 Windows 所在磁盘开启保护并创建还原点吗？Windows 将预留部分磁盘空间。~システムの保護が無効なため、復元ポイントを作成できません。Windows ドライブで有効にして作成しますか？ディスク領域の一部が確保されます。~حماية النظام معطلة، لذا لا يمكن إنشاء نقطة استعادة. هل تريد تفعيلها على قرص Windows وإنشاء النقطة؟ سيحجز Windows جزءًا من مساحة القرص.~La protección del sistema está desactivada, por lo que no se puede crear un punto de restauración. ¿Activarla en la unidad de Windows y crear el punto? Windows reservará espacio en disco.~A proteção do sistema está desativada, por isso não é possível criar um ponto de restauro. Ativá-la na unidade do Windows e criar o ponto? O Windows reservará espaço em disco.~La protezione sistema è disattivata, quindi non è possibile creare un punto di ripristino. Attivarla sull'unità di Windows e creare il punto? Windows riserverà spazio su disco.~Ochrona systemu jest wyłączona, więc nie można utworzyć punktu przywracania. Włączyć ją dla dysku z Windows i utworzyć punkt? Windows zarezerwuje miejsce na dysku.~시스템 보호가 꺼져 있어 복원 지점을 만들 수 없습니다. Windows 드라이브에서 켜고 복원 지점을 만드시겠습니까? 디스크 공간 일부가 예약됩니다.
"""

for ligne in TABLE_31.strip().splitlines():
    cle, fr, en, *textes = ligne.split("~")
    assert len(textes) == len(CODES_3), cle
    NOUVEAUX[cle] = (fr, en)
    for code, texte in zip(CODES_3, textes):
        AUTRES[code][cle] = texte


# 1.39 : santé de la batterie
TABLE_32 = """
op_battery~Santé de la batterie~Battery health~Akkuzustand~Состояние батареи~电池健康~バッテリーの状態~حالة البطارية~Estado de la batería~Saúde da bateria~Stato della batteria~Kondycja baterii~배터리 상태
aide_battery~Compare la capacité actuelle de la batterie à sa capacité d'origine. Lecture seule.~Compares the battery's current capacity with its original capacity. Read-only.~Vergleicht die aktuelle Kapazität des Akkus mit der ursprünglichen. Nur Lesen.~Сравнивает текущую ёмкость батареи с исходной. Только чтение.~比较电池当前容量与出厂容量。仅读取。~バッテリーの現在の容量を元の容量と比較します。読み取り専用です。~يقارن سعة البطارية الحالية بسعتها الأصلية. للقراءة فقط.~Compara la capacidad actual de la batería con la original. Solo lectura.~Compara a capacidade atual da bateria com a original. Somente leitura.~Confronta la capacità attuale della batteria con quella originale. Sola lettura.~Porównuje obecną pojemność baterii z pierwotną. Tylko odczyt.~배터리의 현재 용량을 원래 용량과 비교합니다. 읽기 전용입니다.
bat_nom~Batterie {n} : {nom}~Battery {n}: {nom}~Akku {n}: {nom}~Батарея {n}: {nom}~电池 {n}：{nom}~バッテリー {n}：{nom}~البطارية {n}: {nom}~Batería {n}: {nom}~Bateria {n}: {nom}~Batteria {n}: {nom}~Bateria {n}: {nom}~배터리 {n}: {nom}
bat_capacite~Capacité : {actuelle} Wh, contre {origine} Wh à l'origine~Capacity: {actuelle} Wh, originally {origine} Wh~Kapazität: {actuelle} Wh, ursprünglich {origine} Wh~Ёмкость: {actuelle} Вт·ч, изначально {origine} Вт·ч~容量：{actuelle} Wh，出厂时 {origine} Wh~容量：{actuelle} Wh（元は {origine} Wh）~السعة: {actuelle} واط ساعة، والأصلية {origine} واط ساعة~Capacidad: {actuelle} Wh, originalmente {origine} Wh~Capacidade: {actuelle} Wh, originalmente {origine} Wh~Capacità: {actuelle} Wh, in origine {origine} Wh~Pojemność: {actuelle} Wh, pierwotnie {origine} Wh~용량: {actuelle} Wh, 원래 {origine} Wh
bat_sante~Santé : {pct} %  •  Cycles de charge : {cycles}~Health: {pct}%  •  Charge cycles: {cycles}~Zustand: {pct} %  •  Ladezyklen: {cycles}~Состояние: {pct} %  •  Циклы заряда: {cycles}~健康度：{pct}%  •  充电循环：{cycles}~状態：{pct}%  •  充電サイクル：{cycles}~الحالة: {pct}%  •  دورات الشحن: {cycles}~Salud: {pct} %  •  Ciclos de carga: {cycles}~Saúde: {pct}%  •  Ciclos de carga: {cycles}~Stato: {pct}%  •  Cicli di ricarica: {cycles}~Kondycja: {pct}%  •  Cykle ładowania: {cycles}~상태: {pct}%  •  충전 주기: {cycles}
bat_cycles_inconnus~non communiqués~not reported~nicht gemeldet~не сообщаются~未提供~取得できません~غير متوفرة~no disponibles~não informados~non comunicati~brak danych~제공되지 않음
bat_bon~Batterie en bon état~Battery in good condition~Akku in gutem Zustand~Батарея в хорошем состоянии~电池状态良好~バッテリーは良好です~البطارية في حالة جيدة~Batería en buen estado~Bateria em bom estado~Batteria in buono stato~Bateria w dobrym stanie~배터리 상태 양호
bat_usee~Batterie usée : autonomie réduite, normal avec l'âge~Worn battery: shorter runtime, normal with age~Akku abgenutzt: kürzere Laufzeit, mit dem Alter normal~Батарея изношена: время работы меньше, это нормально с возрастом~电池有损耗：续航缩短，属于正常老化~バッテリーが劣化しています：使用時間が短くなります（経年では正常）~البطارية مستهلكة: مدة تشغيل أقصر، وهذا طبيعي مع التقادم~Batería desgastada: menos autonomía, normal con el tiempo~Bateria desgastada: menor autonomia, normal com o tempo~Batteria usurata: autonomia ridotta, normale con il tempo~Bateria zużyta: krótszy czas pracy, to normalne z wiekiem~배터리 마모: 사용 시간 감소, 노화에 따른 정상 현상
bat_faible~Batterie très usée : un remplacement est à envisager~Badly worn battery: consider replacing it~Akku stark abgenutzt: Austausch erwägen~Батарея сильно изношена: стоит подумать о замене~电池损耗严重：建议考虑更换~バッテリーの劣化が大きいため、交換を検討してください~البطارية مستهلكة جدًا: يُنصح بالتفكير في استبدالها~Batería muy desgastada: conviene pensar en cambiarla~Bateria muito desgastada: considere substituí-la~Batteria molto usurata: valutare la sostituzione~Bateria mocno zużyta: warto rozważyć wymianę~배터리 마모가 심함: 교체를 고려하세요
bat_inconnue~La batterie ne communique pas sa capacité : usure impossible à évaluer~The battery does not report its capacity: wear cannot be assessed~Der Akku meldet seine Kapazität nicht: Verschleiß nicht beurteilbar~Батарея не сообщает ёмкость: износ оценить невозможно~电池未提供容量：无法评估损耗~バッテリーが容量を報告しないため、劣化を判定できません~البطارية لا تُبلغ عن سعتها: يتعذّر تقييم الاستهلاك~La batería no indica su capacidad: no se puede evaluar el desgaste~A bateria não informa a capacidade: não é possível avaliar o desgaste~La batteria non comunica la capacità: impossibile valutarne l'usura~Bateria nie podaje pojemności: nie można ocenić zużycia~배터리가 용량을 알려주지 않아 마모를 평가할 수 없습니다
bat_aucune~Aucune batterie détectée~No battery detected~Kein Akku erkannt~Батарея не обнаружена~未检测到电池~バッテリーが検出されません~لم يتم اكتشاف أي بطارية~No se ha detectado ninguna batería~Nenhuma bateria detectada~Nessuna batteria rilevata~Nie wykryto baterii~감지된 배터리 없음
"""

for ligne in TABLE_32.strip().splitlines():
    cle, fr, en, *textes = ligne.split("~")
    assert len(textes) == len(CODES_3), cle
    NOUVEAUX[cle] = (fr, en)
    for code, texte in zip(CODES_3, textes):
        AUTRES[code][cle] = texte


# 1.39 : test de la mémoire et réparation du réseau
TABLE_33 = """
op_memory~Test de la mémoire~Memory test~Speichertest~Проверка памяти~内存测试~メモリテスト~اختبار الذاكرة~Prueba de memoria~Teste de memória~Test della memoria~Test pamięci~메모리 검사
aide_memory~Écrit puis relit des motifs dans la mémoire libre. Ne modifie rien sur le PC.~Writes patterns into free memory and reads them back. Changes nothing on the PC.~Schreibt Muster in den freien Speicher und liest sie zurück. Ändert nichts am PC.~Записывает шаблоны в свободную память и считывает их. На компьютере ничего не меняется.~向空闲内存写入测试数据再读回。不会更改电脑上的任何内容。~空きメモリにパターンを書き込んで読み戻します。PC には何も変更を加えません。~يكتب أنماطًا في الذاكرة الحرة ثم يقرؤها. لا يغيّر شيئًا في الجهاز.~Escribe patrones en la memoria libre y los vuelve a leer. No modifica nada en el PC.~Grava padrões na memória livre e os relê. Não altera nada no PC.~Scrive schemi nella memoria libera e li rilegge. Non modifica nulla sul PC.~Zapisuje wzorce w wolnej pamięci i odczytuje je. Niczego nie zmienia w komputerze.~여유 메모리에 패턴을 쓰고 다시 읽습니다. PC에는 아무것도 변경하지 않습니다.
confirmer_memoire~Le test occupe la majeure partie de la mémoire libre et le processeur pendant toute sa durée. Fermez les logiciels inutiles ; le PC peut ralentir. Vous pouvez l'arrêter à tout moment.~The test uses most of the free memory and the processor for its whole duration. Close programs you do not need; the PC may slow down. You can stop it at any time.~Der Test belegt während der gesamten Dauer den größten Teil des freien Speichers und den Prozessor. Unnötige Programme schließen; der PC kann langsamer werden. Er lässt sich jederzeit anhalten.~Всё время теста заняты большая часть свободной памяти и процессор. Закройте лишние программы; компьютер может замедлиться. Тест можно остановить в любой момент.~测试全程占用大部分空闲内存和处理器。请关闭不需要的程序；电脑可能变慢。可随时停止。~テスト中は空きメモリの大部分とプロセッサを使います。不要なアプリを閉じてください。PC が遅くなることがあります。いつでも停止できます。~يستخدم الاختبار معظم الذاكرة الحرة والمعالج طوال مدته. أغلق البرامج غير الضرورية؛ قد يتباطأ الجهاز. يمكنك إيقافه في أي وقت.~La prueba ocupa la mayor parte de la memoria libre y el procesador mientras dura. Cierra los programas que no necesites; el PC puede ir más lento. Puedes detenerla en cualquier momento.~O teste ocupa a maior parte da memória livre e o processador durante toda a duração. Feche os programas desnecessários; o PC pode ficar lento. Você pode pará-lo a qualquer momento.~Il test occupa gran parte della memoria libera e il processore per tutta la sua durata. Chiudi i programmi non necessari; il PC può rallentare. Puoi fermarlo in qualsiasi momento.~Przez cały czas test zajmuje większość wolnej pamięci i procesor. Zamknij niepotrzebne programy; komputer może zwolnić. Można go w każdej chwili zatrzymać.~검사하는 동안 여유 메모리 대부분과 프로세서를 사용합니다. 필요 없는 프로그램을 닫으세요. PC가 느려질 수 있습니다. 언제든지 중지할 수 있습니다.
mem_debut~Test de {taille} de mémoire libre, environ {n} min…~Testing {taille} of free memory, about {n} min…~{taille} freier Speicher werden getestet, ca. {n} Min.…~Проверяется свободная память: {taille}, около {n} мин…~正在测试 {taille} 空闲内存，约 {n} 分钟…~空きメモリ {taille} をテストしています（約 {n} 分）…~جارٍ اختبار {taille} من الذاكرة الحرة، نحو {n} دقيقة…~Probando {taille} de memoria libre, unos {n} min…~Testando {taille} de memória livre, cerca de {n} min…~Test di {taille} di memoria libera, circa {n} min…~Testowanie {taille} wolnej pamięci, około {n} min…~여유 메모리 {taille} 검사 중, 약 {n}분…
mem_ok~Aucune erreur : {taille} testés sur {totale} installés, {cycles} cycle(s) complet(s)~No errors: {taille} tested out of {totale} installed, {cycles} full cycle(s)~Keine Fehler: {taille} von {totale} getestet, {cycles} vollständige(r) Durchlauf/Durchläufe~Ошибок нет: проверено {taille} из {totale}, полных циклов: {cycles}~未发现错误：共 {totale}，已测试 {taille}，完整循环 {cycles} 次~エラーなし：搭載 {totale} のうち {taille} をテスト、{cycles} 周完了~لا أخطاء: اختُبر {taille} من أصل {totale}، دورات كاملة: {cycles}~Sin errores: {taille} probados de {totale} instalados, {cycles} ciclo(s) completo(s)~Nenhum erro: {taille} testados de {totale} instalados, {cycles} ciclo(s) completo(s)~Nessun errore: {taille} testati su {totale} installati, {cycles} ciclo/i completo/i~Brak błędów: przetestowano {taille} z {totale}, pełne cykle: {cycles}~오류 없음: 설치된 {totale} 중 {taille} 검사, 전체 주기 {cycles}회
mem_limite~La mémoire utilisée par Windows et vos logiciels n'a pas été testée. En cas de plantages inexpliqués, lancez le « Diagnostic de mémoire Windows ».~Memory used by Windows and your programs was not tested. If you still have unexplained crashes, run “Windows Memory Diagnostic”.~Der von Windows und Programmen belegte Speicher wurde nicht getestet. Bei unerklärlichen Abstürzen die „Windows-Speicherdiagnose“ ausführen.~Память, занятая Windows и программами, не проверялась. При необъяснимых сбоях запустите «Средство проверки памяти Windows».~Windows 和程序正在使用的内存未被测试。如仍有原因不明的崩溃，请运行“Windows 内存诊断”。~Windows とアプリが使用中のメモリはテストしていません。原因不明のクラッシュが続く場合は「Windows メモリ診断」を実行してください。~لم تُختبر الذاكرة التي يستخدمها Windows وبرامجك. إذا استمرت الأعطال غير المفسَّرة، شغّل «تشخيص ذاكرة Windows».~No se ha probado la memoria usada por Windows y tus programas. Si sigue habiendo fallos inexplicables, ejecuta el «Diagnóstico de memoria de Windows».~A memória usada pelo Windows e pelos programas não foi testada. Se houver travamentos sem explicação, execute o “Diagnóstico de Memória do Windows”.~La memoria usata da Windows e dai programmi non è stata testata. In caso di arresti inspiegabili, esegui «Diagnostica memoria Windows».~Pamięć używana przez system i programy nie została przetestowana. Przy niewyjaśnionych awariach uruchom „Diagnostykę pamięci systemu Windows”.~Windows와 프로그램이 사용 중인 메모리는 검사하지 않았습니다. 원인 모를 충돌이 계속되면 ‘Windows 메모리 진단’을 실행하세요.
mem_erreurs~Erreurs de mémoire dans {n} zone(s) de 1 Mo (essais : {essais})~Memory errors in {n} 1 MB block(s) (tests: {essais})~Speicherfehler in {n} Block/Blöcken von 1 MB (Tests: {essais})~Ошибки памяти в блоках по 1 МБ: {n} (тесты: {essais})~在 {n} 个 1 MB 区块中发现内存错误（测试：{essais}）~1 MB のブロック {n} 個でメモリエラー（テスト：{essais}）~أخطاء ذاكرة في {n} من الكتل بحجم 1 ميغابايت (الاختبارات: {essais})~Errores de memoria en {n} bloque(s) de 1 MB (pruebas: {essais})~Erros de memória em {n} bloco(s) de 1 MB (testes: {essais})~Errori di memoria in {n} blocchi da 1 MB (test: {essais})~Błędy pamięci w {n} blokach po 1 MB (testy: {essais})~1MB 블록 {n}개에서 메모리 오류 (검사: {essais})
mem_conseil~Désactivez l'overclocking et le profil XMP/EXPO dans le BIOS, puis relancez le test. Si l'erreur persiste, testez les barrettes une par une.~Turn off overclocking and the XMP/EXPO profile in the BIOS, then run the test again. If errors remain, test the memory sticks one at a time.~Übertakten und XMP/EXPO-Profil im BIOS deaktivieren und erneut testen. Bleiben die Fehler, die Riegel einzeln testen.~Отключите разгон и профиль XMP/EXPO в BIOS и повторите тест. Если ошибки остаются, проверьте планки по одной.~请在 BIOS 中关闭超频和 XMP/EXPO 配置后重新测试。如仍有错误，请逐条测试内存条。~BIOS でオーバークロックと XMP/EXPO を無効にして再テストしてください。エラーが続く場合はメモリを 1 枚ずつテストします。~عطّل كسر السرعة وملف XMP/EXPO في BIOS ثم أعد الاختبار. إذا استمرت الأخطاء، اختبر شرائح الذاكرة واحدة تلو الأخرى.~Desactiva el overclocking y el perfil XMP/EXPO en la BIOS y repite la prueba. Si persiste, prueba los módulos uno a uno.~Desative o overclock e o perfil XMP/EXPO na BIOS e repita o teste. Se persistir, teste os módulos um de cada vez.~Disattiva l'overclock e il profilo XMP/EXPO nel BIOS e ripeti il test. Se l'errore resta, prova i moduli uno alla volta.~Wyłącz podkręcanie i profil XMP/EXPO w BIOS, a potem powtórz test. Jeśli błędy zostaną, sprawdzaj moduły pojedynczo.~BIOS에서 오버클럭과 XMP/EXPO 프로필을 끄고 다시 검사하세요. 오류가 계속되면 메모리를 하나씩 검사하세요.
mem_arrete~Test arrêté avant la fin : aucune erreur relevée jusque-là~Test stopped before the end: no errors found so far~Test vorzeitig beendet: bis dahin keine Fehler~Тест прерван: до этого момента ошибок не найдено~测试提前停止：目前未发现错误~テストを途中で停止しました：それまでにエラーはありません~توقف الاختبار قبل نهايته: لا أخطاء حتى الآن~Prueba detenida antes del final: sin errores hasta ahora~Teste interrompido antes do fim: nenhum erro até agora~Test interrotto prima della fine: nessun errore finora~Test przerwany przed końcem: dotąd bez błędów~검사가 중간에 중지됨: 지금까지 오류 없음
mem_insuffisante~Pas assez de mémoire libre pour un test utile : fermez des logiciels puis recommencez.~Not enough free memory for a useful test: close some programs and try again.~Nicht genug freier Speicher für einen sinnvollen Test: Programme schließen und erneut versuchen.~Недостаточно свободной памяти для теста: закройте программы и повторите.~空闲内存不足，无法进行有效测试：请关闭一些程序后重试。~有効なテストに必要な空きメモリがありません。アプリを閉じて再試行してください。~لا توجد ذاكرة حرة كافية لاختبار مفيد: أغلق بعض البرامج ثم أعد المحاولة.~No hay memoria libre suficiente para una prueba útil: cierra programas y vuelve a intentarlo.~Memória livre insuficiente para um teste útil: feche programas e tente de novo.~Memoria libera insufficiente per un test utile: chiudi qualche programma e riprova.~Za mało wolnej pamięci na przydatny test: zamknij programy i spróbuj ponownie.~의미 있는 검사를 하기에 여유 메모리가 부족합니다. 프로그램을 닫고 다시 시도하세요.
op_netfix~Réparer le réseau~Repair the network~Netzwerk reparieren~Восстановить сеть~修复网络~ネットワークを修復~إصلاح الشبكة~Reparar la red~Reparar a rede~Ripara la rete~Napraw sieć~네트워크 복구
op_netreset~Réinitialiser le réseau (redémarrage nécessaire)…~Reset the network (restart required)…~Netzwerk zurücksetzen (Neustart nötig)…~Сбросить сеть (нужна перезагрузка)…~重置网络（需要重启）…~ネットワークをリセット（再起動が必要）…~إعادة تعيين الشبكة (تتطلب إعادة التشغيل)…~Restablecer la red (requiere reiniciar)…~Redefinir a rede (requer reinício)…~Reimposta la rete (richiede riavvio)…~Zresetuj sieć (wymaga restartu)…~네트워크 초기화(다시 시작 필요)…
confirmer_netfix~La réparation vide le cache DNS et redemande une adresse IP : la connexion est coupée quelques instants et les téléchargements en cours peuvent échouer. Continuer ?~The repair clears the DNS cache and requests a new IP address: the connection drops briefly and ongoing downloads may fail. Continue?~Die Reparatur leert den DNS-Cache und fordert eine neue IP-Adresse an: Die Verbindung wird kurz getrennt, laufende Downloads können abbrechen. Fortfahren?~Будет очищен кэш DNS и запрошен новый IP-адрес: связь ненадолго прервётся, загрузки могут не завершиться. Продолжить?~修复会清除 DNS 缓存并重新获取 IP 地址：网络会短暂中断，正在进行的下载可能失败。继续吗？~DNS キャッシュを消去して IP アドレスを再取得します。接続が一時的に切れ、ダウンロードが失敗することがあります。続行しますか？~سيمسح الإصلاح ذاكرة DNS المؤقتة ويطلب عنوان IP جديدًا: ينقطع الاتصال لحظات وقد تفشل التنزيلات الجارية. هل تريد المتابعة؟~La reparación vacía la caché DNS y pide una nueva dirección IP: la conexión se corta un momento y las descargas en curso pueden fallar. ¿Continuar?~O reparo limpa o cache DNS e pede um novo endereço IP: a conexão cai por instantes e downloads em andamento podem falhar. Continuar?~La riparazione svuota la cache DNS e richiede un nuovo indirizzo IP: la connessione si interrompe per poco e i download in corso possono fallire. Continuare?~Naprawa czyści pamięć DNS i pobiera nowy adres IP: połączenie na chwilę zniknie, a trwające pobierania mogą się nie udać. Kontynuować?~DNS 캐시를 비우고 IP 주소를 다시 받습니다. 연결이 잠시 끊기고 진행 중인 다운로드가 실패할 수 있습니다. 계속할까요?
confirmer_netreset~Winsock et TCP/IP vont être réinitialisés. Des réglages faits à la main (IP fixe, serveurs DNS, VPN) peuvent être perdus, et un redémarrage sera nécessaire. La configuration actuelle est d'abord enregistrée dans un fichier. Continuer ?~Winsock and TCP/IP will be reset. Manual settings (static IP, DNS servers, VPN) may be lost, and a restart will be required. The current configuration is saved to a file first. Continue?~Winsock und TCP/IP werden zurückgesetzt. Manuelle Einstellungen (feste IP, DNS-Server, VPN) können verloren gehen, ein Neustart ist nötig. Die aktuelle Konfiguration wird zuerst in einer Datei gespeichert. Fortfahren?~Winsock и TCP/IP будут сброшены. Ручные настройки (статический IP, DNS, VPN) могут пропасть, потребуется перезагрузка. Текущая конфигурация сначала сохраняется в файл. Продолжить?~将重置 Winsock 和 TCP/IP。手动设置（固定 IP、DNS 服务器、VPN）可能丢失，并需要重启。当前配置会先保存到文件。继续吗？~Winsock と TCP/IP をリセットします。手動設定（固定 IP、DNS サーバー、VPN）が失われる可能性があり、再起動が必要です。現在の設定は先にファイルへ保存します。続行しますか？~ستتم إعادة تعيين Winsock وTCP/IP. قد تُفقد الإعدادات اليدوية (IP ثابت وخوادم DNS وVPN) وسيلزم إعادة التشغيل. تُحفظ الإعدادات الحالية أولًا في ملف. هل تريد المتابعة؟~Se restablecerán Winsock y TCP/IP. Los ajustes manuales (IP fija, DNS, VPN) pueden perderse y habrá que reiniciar. Antes se guarda la configuración actual en un archivo. ¿Continuar?~O Winsock e o TCP/IP serão redefinidos. Ajustes manuais (IP fixo, DNS, VPN) podem ser perdidos e será preciso reiniciar. A configuração atual é salva antes em um arquivo. Continuar?~Winsock e TCP/IP verranno reimpostati. Le impostazioni manuali (IP fisso, DNS, VPN) possono andare perse e servirà un riavvio. La configurazione attuale viene prima salvata in un file. Continuare?~Winsock i TCP/IP zostaną zresetowane. Ręczne ustawienia (stały IP, DNS, VPN) mogą przepaść i potrzebny będzie restart. Bieżąca konfiguracja jest najpierw zapisywana do pliku. Kontynuować?~Winsock과 TCP/IP를 초기화합니다. 수동 설정(고정 IP, DNS 서버, VPN)이 사라질 수 있으며 다시 시작해야 합니다. 현재 구성은 먼저 파일로 저장됩니다. 계속할까요?
netfix_ok~La connexion fonctionne à nouveau~The connection works again~Die Verbindung funktioniert wieder~Соединение снова работает~网络连接已恢复~接続が回復しました~عاد الاتصال إلى العمل~La conexión vuelve a funcionar~A conexão voltou a funcionar~La connessione funziona di nuovo~Połączenie znów działa~연결이 다시 작동합니다
netfix_ko~La connexion ne fonctionne toujours pas.~The connection still does not work.~Die Verbindung funktioniert noch nicht.~Соединение всё ещё не работает.~网络仍无法连接。~まだ接続できません。~لا يزال الاتصال لا يعمل.~La conexión sigue sin funcionar.~A conexão continua sem funcionar.~La connessione non funziona ancora.~Połączenie nadal nie działa.~여전히 연결되지 않습니다.
netreset_sauvegarde~Configuration réseau enregistrée : {chemin}~Network configuration saved: {chemin}~Netzwerkkonfiguration gespeichert: {chemin}~Конфигурация сети сохранена: {chemin}~网络配置已保存：{chemin}~ネットワーク設定を保存しました：{chemin}~تم حفظ إعدادات الشبكة: {chemin}~Configuración de red guardada: {chemin}~Configuração de rede salva: {chemin}~Configurazione di rete salvata: {chemin}~Zapisano konfigurację sieci: {chemin}~네트워크 구성 저장됨: {chemin}
netreset_sans_sauvegarde~Configuration réseau impossible à enregistrer : rien n'a été réinitialisé.~Could not save the network configuration: nothing was reset.~Netzwerkkonfiguration konnte nicht gespeichert werden: nichts wurde zurückgesetzt.~Не удалось сохранить конфигурацию сети: ничего не сброшено.~无法保存网络配置：未重置任何内容。~ネットワーク設定を保存できないため、何もリセットしていません。~تعذّر حفظ إعدادات الشبكة: لم تتم إعادة تعيين أي شيء.~No se pudo guardar la configuración de red: no se ha restablecido nada.~Não foi possível salvar a configuração de rede: nada foi redefinido.~Impossibile salvare la configurazione di rete: non è stato reimpostato nulla.~Nie udało się zapisać konfiguracji sieci: niczego nie zresetowano.~네트워크 구성을 저장할 수 없어 아무것도 초기화하지 않았습니다.
netreset_ok~Réseau réinitialisé. Redémarrez l'ordinateur pour terminer.~Network reset. Restart the computer to finish.~Netzwerk zurückgesetzt. Zum Abschluss den Computer neu starten.~Сеть сброшена. Перезагрузите компьютер для завершения.~网络已重置。请重启电脑以完成操作。~ネットワークをリセットしました。PC を再起動して完了してください。~تمت إعادة تعيين الشبكة. أعد تشغيل الحاسوب لإكمال العملية.~Red restablecida. Reinicia el equipo para terminar.~Rede redefinida. Reinicie o computador para concluir.~Rete reimpostata. Riavvia il computer per completare.~Sieć zresetowana. Uruchom ponownie komputer, aby zakończyć.~네트워크를 초기화했습니다. 마치려면 컴퓨터를 다시 시작하세요.
netreset_partiel~Réinitialisation en partie effectuée (certains éléments sont protégés par Windows). Redémarrez l'ordinateur pour terminer.~Reset partly done (Windows protects some items). Restart the computer to finish.~Zurücksetzen teilweise durchgeführt (Windows schützt einige Elemente). Zum Abschluss neu starten.~Сброс выполнен частично (часть элементов защищена Windows). Перезагрузите компьютер.~已部分重置（某些项目受 Windows 保护）。请重启电脑以完成操作。~一部をリセットしました（一部の項目は Windows に保護されています）。PC を再起動してください。~تمت إعادة التعيين جزئيًا (بعض العناصر يحميها Windows). أعد تشغيل الحاسوب.~Restablecimiento parcial (Windows protege algunos elementos). Reinicia el equipo para terminar.~Redefinição parcial (o Windows protege alguns itens). Reinicie o computador para concluir.~Reimpostazione parziale (Windows protegge alcuni elementi). Riavvia il computer.~Reset częściowy (część elementów chroni system). Uruchom ponownie komputer.~일부만 초기화했습니다(일부 항목은 Windows가 보호). 컴퓨터를 다시 시작하세요.
netreset_echec~La réinitialisation a échoué.~The reset failed.~Das Zurücksetzen ist fehlgeschlagen.~Сброс не удался.~重置失败。~リセットに失敗しました。~فشلت إعادة التعيين.~El restablecimiento ha fallado.~A redefinição falhou.~Reimpostazione non riuscita.~Reset się nie powiódł.~초기화하지 못했습니다.
mem_duree~Durée du test (plus il est long, plus il est fiable) :~Test duration (the longer, the more reliable):~Testdauer (je länger, desto zuverlässiger):~Длительность теста (чем дольше, тем надёжнее):~测试时长（越长越可靠）：~テスト時間（長いほど信頼性が高くなります）：~مدة الاختبار (كلما طالت زادت موثوقيته):~Duración de la prueba (cuanto más larga, más fiable):~Duração do teste (quanto mais longo, mais confiável):~Durata del test (più è lungo, più è affidabile):~Czas testu (im dłuższy, tym pewniejszy):~검사 시간(길수록 신뢰도가 높음):
mem_minutes~{n} min~{n} min~{n} Min.~{n} мин~{n} 分钟~{n} 分~{n} دقيقة~{n} min~{n} min~{n} min~{n} min~{n}분
mem_lancer~Lancer le test~Start the test~Test starten~Запустить тест~开始测试~テストを開始~بدء الاختبار~Iniciar prueba~Iniciar teste~Avvia test~Uruchom test~검사 시작
mem_cycle_ok~Cycle {n} terminé : aucune erreur~Cycle {n} finished: no errors~Durchlauf {n} beendet: keine Fehler~Цикл {n} завершён: ошибок нет~第 {n} 次循环完成：无错误~{n} 周目が完了：エラーなし~انتهت الدورة {n}: لا أخطاء~Ciclo {n} terminado: sin errores~Ciclo {n} concluído: nenhum erro~Ciclo {n} terminato: nessun errore~Cykl {n} zakończony: bez błędów~{n}번째 주기 완료: 오류 없음
mem_cycle_ko~Cycle {n} terminé : {e} zone(s) en erreur~Cycle {n} finished: {e} block(s) with errors~Durchlauf {n} beendet: {e} fehlerhafte(r) Block/Blöcke~Цикл {n} завершён: блоков с ошибками: {e}~第 {n} 次循环完成：{e} 个区块有错误~{n} 周目が完了：エラーのあるブロック {e} 個~انتهت الدورة {n}: كتل بها أخطاء: {e}~Ciclo {n} terminado: {e} bloque(s) con errores~Ciclo {n} concluído: {e} bloco(s) com erros~Ciclo {n} terminato: {e} blocchi con errori~Cykl {n} zakończony: bloki z błędami: {e}~{n}번째 주기 완료: 오류 블록 {e}개
mem_t_fixes~motifs fixes~fixed patterns~feste Muster~постоянные шаблоны~固定图案~固定パターン~أنماط ثابتة~patrones fijos~padrões fixos~schemi fissi~stałe wzorce~고정 패턴
mem_t_bits~bits baladeurs~walking bits~wandernde Bits~бегущие биты~移位位测试~ウォーキングビット~البتات المتنقلة~bits móviles~bits móveis~bit mobili~wędrujące bity~워킹 비트
mem_t_hasard~données aléatoires~random data~Zufallsdaten~случайные данные~随机数据~ランダムデータ~بيانات عشوائية~datos aleatorios~dados aleatórios~dati casuali~dane losowe~무작위 데이터
mem_t_copie~copie de blocs~block copy~Blockkopie~копирование блоков~区块复制~ブロックコピー~نسخ الكتل~copia de bloques~cópia de blocos~copia di blocchi~kopiowanie bloków~블록 복사
mem_t_retention~rétention~retention~Datenerhalt~удержание данных~数据保持~データ保持~الاحتفاظ بالبيانات~retención~retenção~ritenzione~utrzymanie danych~데이터 유지
"""

for ligne in TABLE_33.strip().splitlines():
    cle, fr, en, *textes = ligne.split("~")
    assert len(textes) == len(CODES_3), cle
    NOUVEAUX[cle] = (fr, en)
    for code, texte in zip(CODES_3, textes):
        AUTRES[code][cle] = texte
