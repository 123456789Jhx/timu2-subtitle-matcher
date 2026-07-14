<template>
  <div id="app">
    <el-menu :default-active="$route.path" mode="horizontal" router>
      <el-menu-item index="/">字幕解析</el-menu-item>
      <el-menu-item index="/materials">素材库</el-menu-item>
    </el-menu>
    <div style="padding: 20px; max-width: 1400px; margin: 0 auto;">
      <router-view />
    </div>
  </div>
</template>
