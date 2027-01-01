cmake_minimum_required(VERSION 3.10)
project(dynnav_c07_next_best_view)
find_package(ament_cmake REQUIRED)
install(PROGRAMS next_best_view.py DESTINATION lib/${PROJECT_NAME})
install(FILES frontier_core.py
  "${CMAKE_CURRENT_SOURCE_DIR}/../../../contributions/07_next_best_view/code/nbv_scoring.py"
  DESTINATION lib/${PROJECT_NAME})
install(DIRECTORY launch DESTINATION share/${PROJECT_NAME})
ament_package()
