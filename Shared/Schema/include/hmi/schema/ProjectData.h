#pragma once

#include "ConnectionData.h"
#include "ScreenData.h"
#include "VariableData.h"

#include <QByteArray>
#include <QJsonObject>
#include <QList>
#include <QString>

#include <optional>

namespace hmi::schema {

struct ProjectData {
    // REQ-PRJ-007: プロジェクト JSON の形式のバージョン。形式を互換性なく変えるときに上げ、
    // 旧バージョンは migrateToCurrent で現行バージョンへ移す。`version` キーの無い JSON は、
    // バージョン 0 として扱う。
    static constexpr int kCurrentVersion = 1;

    QString project;
    QList<ScreenData> screens;

    // Task 39: Project レベルの変数（タグ）定義。optional 配列で、空のとき toJson で省略
    // （後方互換）。実行時の現在値はランタイム変数ストア（T41）が保持し、ここは定義のみ。
    QList<VariableData> variables;

    // Phase 7 / MB-1: プロジェクト共通の接続定義（PLC への接続先）。optional 配列で空のとき
    // 省略（後方互換）。VariableData.source.connection がこの id を参照する。
    QList<ConnectionData> connections;

    QJsonObject toJson() const;
    static ProjectData fromJson(const QJsonObject &obj);

    // JSON が Project 形式として有効か（screens が配列で 1 件以上、各要素が
    // ScreenData として有効）を判定する。Editor / Simulator 側はこれが true の
    // ときだけ fromJson の結果を信頼できる。
    // `version` キーがあるときは、0 以上かつ現行バージョン以下の整数であることも要求する。
    static bool isValidJson(const QJsonObject &obj);

    // 旧バージョンの JSON を現行バージョンへ移す。現行バージョンの JSON は、そのまま返す。
    // バージョンが不正な値（数値でない、負、小数、現行より新しい）のときは、変更せずに返し、
    // 拒否は isValidJson に任せる。バージョン 0（`version` キー無し）から 1 への移行は、
    // `version` キーを足すだけで、内容は変わらない。
    static QJsonObject migrateToCurrent(const QJsonObject &obj);

    // JSON バイト列を **検証付きで** パースする。JSON として不正、または Project 形式として
    // 無効（`isValidJson` が false）なら `std::nullopt` を返す。読込側（ProjectIo /
    // ProjectLoader）が個別に「parse → isObject → isValidJson → fromJson」を書くのをやめ、
    // 「検証してから fromJson」を **この 1 箇所に強制**する（検証の取りこぼし防止）。
    // ファイル / QUrl の読込は OS I/O なので利用側アプリに残し、ここはバイト列のみ受ける
    //（Schema は QFile を持たず、データ + JSON の責務に閉じる）。
    static std::optional<ProjectData> parseValidated(const QByteArray &json);
};

} // namespace hmi::schema
