// Cafeta – native LXQt plugin integration test.
//
// @author    Mihai Calin Simion <simion.mihai.calin@gmail.com> | https://smcstylus.com
// @copyright Copyright (c) 2026 Mihai Calin Simion
// @license   GPL-3.0-or-later, see the LICENSE file
// @link      https://github.com/smcstylus/cafeta
#include "ilxqtpanelplugin.h"
#include <QApplication>
#include <QAction>
#include <QDBusInterface>
#include <QDBusMessage>
#include <QMenu>
#include <QFileInfo>
#include <QMessageBox>
#include <QPluginLoader>
#include <QSettings>
#include <QTemporaryDir>
#include <QToolButton>
#include <QThread>
#include <cstdlib>
#include <iostream>
#define CHECK(value) do { if (!(value)) { std::cerr << "Failed line " << __LINE__ << std::endl; std::abort(); } } while (0)
int main(int argc, char **argv) {
    QTemporaryDir temporary;
    qputenv("XDG_CONFIG_HOME",temporary.path().toUtf8());
    QApplication app(argc,argv);
    QPluginLoader loader(QFileInfo(QString::fromLocal8Bit(argv[1])).absoluteFilePath());
    auto library = qobject_cast<ILXQtPanelPluginLibrary *>(loader.instance());
    if (!library) std::cerr << loader.errorString().toStdString() << std::endl;
    CHECK(library);
    auto plugin = library->instance({nullptr,nullptr,nullptr});
    auto button = qobject_cast<QToolButton *>(plugin->widget());
    CHECK(button);
    CHECK(button->text() == QString::fromUtf8("💤"));
    auto menus = button->findChildren<QMenu *>();
    CHECK(menus.size() == 2);
    auto menu = menus[0];
    CHECK(menu->actions().size() == 13);
    auto languageMenu = menus[1];
    CHECK(languageMenu->actions().size() == 5);
    for (auto action : languageMenu->actions()) {
        action->trigger();
        CHECK(action->isChecked());
        int checked = 0;
        for (auto other : languageMenu->actions()) checked += other->isChecked();
        CHECK(checked == 1);
        CHECK(QSettings("SMCstylus","Cafeta").value("language").toString() == action->data().toString());
        menu->actions().last()->trigger();
        app.processEvents();
        auto dialogs = button->findChildren<QMessageBox *>();
        CHECK(!dialogs.empty());
        CHECK(dialogs.last()->text().contains("0.1.0"));
        dialogs.last()->close();
    }
    if (argc > 2 && QString::fromLocal8Bit(argv[2]) == "--integration") {
        QDBusInterface control("com.smcstylus.Cafeta.Test", "/test", "com.smcstylus.Cafeta.Test", QDBusConnection::sessionBus());
        CHECK(control.isValid());
        auto checkState = [&](int sleep, int screen) {
            for (int retry=0; retry<100; ++retry) {
                auto reply = control.call("State");
                CHECK(reply.type() != QDBusMessage::ErrorMessage);
                if (reply.arguments()[0].toInt() == sleep && reply.arguments()[1].toInt() == screen) return;
                QThread::msleep(10);
                app.processEvents();
            }
            CHECK(false);
        };
        for (int index=2; index<8; ++index) {
            menu->actions()[index]->trigger();
            CHECK(menu->actions()[index]->isChecked());
            int selected=0;
            for (int n=2; n<8; ++n) selected += menu->actions()[n]->isChecked();
            CHECK(selected == 1);
            checkState(1,1);
        }
        CHECK(button->text() == QString::fromUtf8("☕"));
        const auto screenshot = qgetenv("CAFETA_TEST_SCREENSHOT");
        if (!screenshot.isEmpty()) {
            languageMenu->actions()[1]->trigger();
            menu->actions()[5]->trigger();
            menu->show();
            app.processEvents();
            CHECK(menu->grab().save(QString::fromLocal8Bit(screenshot)));
            menu->hide();
        }
        menu->actions()[9]->trigger();
        checkState(0,0);
        for (const auto &failure : {"sleep", "screen"}) {
            control.call("FailNext", failure);
            menu->actions()[2]->trigger();
            CHECK(!menu->actions()[2]->isChecked());
            checkState(0,0);
        }
        menu->actions()[2]->trigger();
        checkState(1,1);
        delete plugin;
        plugin=nullptr;
        checkState(0,0);
        std::cout << "PASS: real D-Bus transport, FD ownership, selection, rollback, unload cleanup\n";
    }
    if (argc > 2 && QString::fromLocal8Bit(argv[2]) == "--live") {
        for (int index=2; index<8; ++index) {
            menu->actions()[index]->trigger();
            CHECK(menu->actions()[index]->isChecked());
        }
        CHECK(button->text() == QString::fromUtf8("☕"));
        menu->actions()[9]->trigger();
        CHECK(button->text() == QString::fromUtf8("💤"));
        std::cout << "PASS: live desktop logind + ScreenSaver acquisition, replacement and release\n";
    }
    delete plugin;
    CHECK(loader.unload());
    std::cout << "PASS: native LXQt plugin loading, icons, five languages, About, cleanup\n";
}
