// Cafeta – native LXQt panel keep-awake widget.
//
// @author    Mihai Calin Simion <simion.mihai.calin@gmail.com> | https://smcstylus.com
// @copyright Copyright (c) 2026 Mihai Calin Simion
// @license   GPL-3.0-or-later, see the LICENSE file
// @link      https://github.com/smcstylus/cafeta
#include "ilxqtpanelplugin.h"
#include "countdown.h"
#include <QAction>
#include <QDBusConnection>
#include <QDBusConnectionInterface>
#include <QDBusMessage>
#include <QDBusReply>
#include <QDBusUnixFileDescriptor>
#include <QFile>
#include <QFont>
#include <QJsonDocument>
#include <QJsonObject>
#include <QLocale>
#include <QMenu>
#include <QMessageBox>
#include <QSettings>
#include <QTimer>
#include <QToolButton>
#include <QUuid>
#include <time.h>

static double nowSeconds() {
    timespec value;
    clock_gettime(CLOCK_BOOTTIME, &value);
    return value.tv_sec + value.tv_nsec / 1e9;
}

class CafetaPlugin final : public QObject, public ILXQtPanelPlugin {
    Q_OBJECT
public:
    explicit CafetaPlugin(const ILXQtPanelPluginStartupInfo &info)
        : ILXQtPanelPlugin(info), config("SMCstylus", "Cafeta"),
          session(QString()), system(QString()) {
        QFile file(":/cafeta/messages.json");
        if (!file.open(QIODevice::ReadOnly))
            throw std::runtime_error("Missing embedded Cafeta translations");
        messages = QJsonDocument::fromJson(file.readAll()).object();
        language = config.value("language", QLocale::system().name().left(2)).toString();
        if (!messages.contains(language)) language = "en";
        button.setAutoRaise(true);
        button.setText(QString::fromUtf8("💤"));
        button.setFont(QFont("Noto Color Emoji", 15));
        button.setAccessibleName("Cafeta");
        menu = new QMenu(&button);
        status = menu->addAction("");
        status->setEnabled(false);
        menu->addSeparator();
        for (int seconds : {1800, 3600, 7200, 14400, 28800, 0}) {
            auto action = menu->addAction("");
            action->setCheckable(true);
            action->setData(seconds);
            durations[seconds] = action;
            connect(action, &QAction::triggered, this, [this, seconds] { start(seconds); });
        }
        menu->addSeparator();
        stopAction = menu->addAction("");
        connect(stopAction, &QAction::triggered, this, &CafetaPlugin::stop);
        menu->addSeparator();
        languageMenu = menu->addMenu("");
        const QList<QPair<QString, QString>> languages = {
            {"en", "EN · English"}, {"ro", "RO · Română"}, {"it", "IT · Italiano"},
            {"de", "DE · Deutsch"}, {"fr", "FR · Français"}};
        for (const auto &entry : languages) {
            auto action = languageMenu->addAction(entry.second);
            action->setCheckable(true);
            action->setData(entry.first);
            languageActions[entry.first] = action;
            connect(action, &QAction::triggered, this, [this, entry] {
                language = entry.first;
                config.setValue("language", language);
                config.sync();
                translate();
            });
        }
        aboutAction = menu->addAction("");
        connect(aboutAction, &QAction::triggered, this, [this] { showAbout(); });
        connect(&button, &QToolButton::clicked, this, [this] {
            if (panel()) willShowWindow(menu);
            const auto pos = panel() ? calculatePopupWindowPos(menu->sizeHint()).topLeft()
                                     : button.mapToGlobal(QPoint(0, button.height()));
            menu->popup(pos);
        });
        connect(&timer, &QTimer::timeout, this, [this] {
            if (countdown.expired(nowSeconds())) stop();
            else if (++ticks % 5 == 0 &&
                     (!system.isConnected() || !session.isConnected() ||
                      system.interface()->serviceOwner("org.freedesktop.login1").value() != systemOwner ||
                      session.interface()->serviceOwner("org.freedesktop.ScreenSaver").value() != sessionOwner)) {
                stop();
                showError("lost");
            }
            refresh();
        });
        timer.setInterval(1000);
        translate();
    }
    ~CafetaPlugin() override { stop(); }
    QWidget *widget() override { return &button; }
    QString themeId() const override { return "Cafeta"; }
    Flags flags() const override { return PreferRightAlignment | SingleInstance; }

private:
    QString text(const QString &key) const { return messages[language].toObject()[key].toString(); }
    void translate() {
        for (auto it = durations.begin(); it != durations.end(); ++it) {
            const int seconds = it.key();
            QString label = seconds == 0 ? text("indefinite") : seconds == 1800 ? text("minutes")
                          : seconds == 3600 ? text("one_hour") : text("hours");
            it.value()->setText(label.replace("{count}", QString::number(seconds < 3600 ? seconds / 60 : seconds / 3600)));
        }
        languageMenu->setTitle(text("language"));
        stopAction->setText(text("stop"));
        aboutAction->setText(text("about"));
        for (auto it = languageActions.begin(); it != languageActions.end(); ++it)
            it.value()->setChecked(it.key() == language);
        refresh();
    }
    bool acquire() {
        const auto id = QUuid::createUuid().toString();
        systemName = "cafeta-system-" + id;
        sessionName = "cafeta-session-" + id;
        system = QDBusConnection::connectToBus(QDBusConnection::SystemBus, systemName);
        session = QDBusConnection::connectToBus(QDBusConnection::SessionBus, sessionName);
        if (!system.isConnected() || !session.isConnected()) return false;
        systemOwner = system.interface()->serviceOwner("org.freedesktop.login1").value();
        sessionOwner = session.interface()->serviceOwner("org.freedesktop.ScreenSaver").value();
        if (systemOwner.isEmpty() || sessionOwner.isEmpty()) return false;
        auto request = QDBusMessage::createMethodCall(systemOwner, "/org/freedesktop/login1",
                                                     "org.freedesktop.login1.Manager", "Inhibit");
        request.setArguments({"idle:sleep", "Cafeta", "Keep awake", "block"});
        QDBusReply<QDBusUnixFileDescriptor> reply = system.call(request, QDBus::Block, 1500);
        if (!reply.isValid() || !reply.value().isValid()) return false;
        descriptor = reply.value();
        request = QDBusMessage::createMethodCall(sessionOwner, "/ScreenSaver", "org.freedesktop.ScreenSaver", "Inhibit");
        request.setArguments({"Cafeta", "Keep awake"});
        QDBusReply<uint> result = session.call(request, QDBus::Block, 1500);
        if (!result.isValid()) return false;
        cookie = result.value();
        hasCookie = true;
        return true;
    }
    void start(int seconds) {
        if (countdown.selected == -1 && !acquire()) {
            stop();
            showError("error");
            return;
        }
        countdown.start(seconds, nowSeconds());
        ticks = 0;
        timer.start();
        refresh();
    }
    void stop() {
        timer.stop();
        if (hasCookie) {
            auto request = QDBusMessage::createMethodCall(sessionOwner, "/ScreenSaver", "org.freedesktop.ScreenSaver", "UnInhibit");
            request.setArguments({cookie});
            session.call(request, QDBus::Block, 1500);
            hasCookie = false;
        }
        descriptor = QDBusUnixFileDescriptor();
        if (!sessionName.isEmpty()) QDBusConnection::disconnectFromBus(sessionName);
        if (!systemName.isEmpty()) QDBusConnection::disconnectFromBus(systemName);
        session = QDBusConnection(QString());
        system = QDBusConnection(QString());
        sessionName.clear(); systemName.clear();
        countdown.stop();
        refresh();
    }
    void refresh() {
        QString symbol = countdown.selected == -1 ? "💤" : countdown.selected == 0 ? "☕" : "⏱";
        QString state = countdown.selected == -1 ? text("off") : countdown.selected == 0 ? text("on_indefinite")
                       : text("on_timed").replace("{count}", QString::number(countdown.minutes(nowSeconds())));
        button.setText(symbol);
        button.setToolTip("Cafeta — " + state);
        status->setText(symbol + "  " + state);
        stopAction->setEnabled(countdown.selected != -1);
        for (auto it = durations.begin(); it != durations.end(); ++it)
            it.value()->setChecked(it.key() == countdown.selected);
    }
    void showError(const QString &key) {
        auto dialog = new QMessageBox(QMessageBox::Warning, "Cafeta", text(key), QMessageBox::NoButton, &button);
        dialog->addButton(text("close"), QMessageBox::AcceptRole);
        dialog->setAttribute(Qt::WA_DeleteOnClose);
        if (panel()) willShowWindow(dialog);
        dialog->show();
    }
    void showAbout() {
        auto dialog = new QMessageBox(&button);
        dialog->setAttribute(Qt::WA_DeleteOnClose);
        dialog->setWindowTitle(text("about"));
        dialog->setTextFormat(Qt::RichText);
        dialog->setText("<h3>☕ Cafeta 0.1.0</h3><p>" + text("description").toHtmlEscaped() +
                        "</p><p>" + text("scope").toHtmlEscaped() +
                        "</p><p>Mihai Calin SIMION<br><a href=\"https://www.smcstylus.com\">www.smcstylus.com</a></p>");
        dialog->addButton(text("close"), QMessageBox::AcceptRole);
        if (panel()) willShowWindow(dialog);
        dialog->show();
    }
    QToolButton button;
    QMenu *menu, *languageMenu;
    QAction *status, *stopAction, *aboutAction;
    QMap<int, QAction *> durations;
    QMap<QString, QAction *> languageActions;
    QSettings config;
    QJsonObject messages;
    QString language, systemName, sessionName, systemOwner, sessionOwner;
    QDBusConnection session, system;
    QDBusUnixFileDescriptor descriptor;
    uint cookie = 0;
    bool hasCookie = false;
    Countdown countdown;
    QTimer timer;
    int ticks = 0;
};

class CafetaLibrary final : public QObject, public ILXQtPanelPluginLibrary {
    Q_OBJECT
    Q_PLUGIN_METADATA(IID "lxqt.org/Panel/PluginInterface/3.0")
    Q_INTERFACES(ILXQtPanelPluginLibrary)
public:
    ILXQtPanelPlugin *instance(const ILXQtPanelPluginStartupInfo &info) const override {
        try {
            return new CafetaPlugin(info);
        } catch (const std::exception &error) {
            qWarning("Cafeta: %s", error.what());
            return nullptr;
        }
    }
};
#include "cafeta.moc"
