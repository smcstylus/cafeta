# Cafeta – CMake build for the LXQt panel widget.
#
# @author    Mihai Calin Simion <simion.mihai.calin@gmail.com> | https://smcstylus.com
# @copyright Copyright (c) 2026 Mihai Calin Simion
# @license   GPL-3.0-or-later, see the LICENSE file
# @link      https://github.com/smcstylus/cafeta
cmake_minimum_required(VERSION 3.16)
project(cafeta VERSION 0.1.0 LANGUAGES CXX)
set(CMAKE_CXX_STANDARD 17)
set(CMAKE_AUTOMOC ON)
set(CMAKE_AUTORCC ON)
include(GNUInstallDirs)
if(NOT DEFINED QT_MAJOR OR NOT DEFINED PANEL_HEADERS)
    message(FATAL_ERROR "Pass -DQT_MAJOR=5 or 6 and -DPANEL_HEADERS=/path/to/pinned/headers")
endif()
find_package(Qt${QT_MAJOR} REQUIRED COMPONENTS Widgets DBus)
add_library(cafeta MODULE cafeta.cpp resources.qrc)
target_include_directories(cafeta SYSTEM PRIVATE "${PANEL_HEADERS}")
target_link_libraries(cafeta PRIVATE Qt${QT_MAJOR}::Widgets Qt${QT_MAJOR}::DBus)
target_compile_options(cafeta PRIVATE -Wall -Wextra -Werror)
install(TARGETS cafeta LIBRARY DESTINATION ${CMAKE_INSTALL_LIBDIR}/lxqt-panel)
install(FILES cafeta.desktop DESTINATION share/lxqt/lxqt-panel)
enable_testing()
add_executable(test-countdown ../tests/test_countdown.cpp)
add_test(NAME countdown COMMAND test-countdown)
add_executable(test-plugin ../tests/test_plugin.cpp)
target_include_directories(test-plugin PRIVATE "${PANEL_HEADERS}")
target_link_libraries(test-plugin PRIVATE Qt${QT_MAJOR}::Widgets Qt${QT_MAJOR}::DBus)
add_test(NAME plugin COMMAND test-plugin $<TARGET_FILE:cafeta>)
set_tests_properties(plugin PROPERTIES ENVIRONMENT "QT_QPA_PLATFORM=offscreen")
