import QtQuick
import QtQuick.Controls.Basic
import QtQuick.Layouts
import QtQuick.Window
ApplicationWindow {
 id: root
 width:1160; height:772; minimumWidth:980; minimumHeight:690
 title:"Sequence"
 flags: Qt.Window | Qt.FramelessWindowHint | Qt.WindowSystemMenuHint | Qt.WindowMinMaxButtonsHint | Qt.WindowCloseButtonHint
 readonly property bool maximized: visibility===Window.Maximized
 function flipSize(){if(maximized)showNormal();else showMaximized()}
 property var s: backend.state
 property int page:0
 property bool light:s.theme===1
 property color ink:light?"#302a24":"#f0f6f4"
 property color sub:light?"#554c43":"#e0edfc"
 property color base:light?"#f5f0e6":s.theme===2?"#10121e":"#0e191e"
 property color panel:light?"#ffffff":s.theme===2?"#202439":"#1b2b32"
 property color accent:s.accent||s.color||(light?"#107664":s.theme===2?"#e4bdfc":"#a4edcf")
 property color onAccent:accent.hslLightness>0.55?"#11252a":"white"
 property color line:Qt.alpha(ink,.09)
 property var titles:["概览","播放队列","收听记录","数据统计","个性化","设置"]
 property var notes:["听完整个歌单后再开始下一轮。重新洗牌会保留进度。","听得越少的歌曲，排在前面的机会越大。","优先播放很久没听过的歌。","重新打乱所有歌曲，忽略收听记录和间隔设置。","综合收听次数和上次播放时间，优先安排容易遗漏的歌。"]
 color:base
 font.family:"Microsoft YaHei UI"
 onClosing: function(e){e.accepted=false;if(s.tray) hide();else Qt.quit()}
 function act(k,v){backend.act(k,v===undefined?"":String(v))}
 function alpha(a){return Qt.alpha(panel,a*s.opacity/100)}
 component Txt: Text {color:ink;font.family:"Microsoft YaHei UI";font.pixelSize:14;elide:Text.ElideRight;verticalAlignment:Text.AlignVCenter}
 component Small: Txt {color:sub;font.pixelSize:12}
 component Card: Rectangle {radius:18;color:root.alpha(1);border.color:line;clip:true}
 component Btn: Button {
  id:btn; property bool primary:false
  implicitHeight:39;implicitWidth:Math.max(74,label.implicitWidth+34);hoverEnabled:true
  background: Rectangle {radius:11;color:btn.primary?accent:Qt.alpha(ink,btn.hovered?.15:.075);opacity:btn.down?.72:1;Behavior on color {ColorAnimation{duration:140}}}
  contentItem: Txt{id:label;text:btn.text;horizontalAlignment:Text.AlignHCenter;color:btn.primary?onAccent:ink;font.pixelSize:13;font.weight:Font.DemiBold}
  MouseArea{anchors.fill:parent;acceptedButtons:Qt.NoButton;cursorShape:Qt.PointingHandCursor}
 }
 component Pick: ComboBox {
  id:pick;implicitWidth:182;implicitHeight:38
  background:Rectangle{radius:10;color:page===0&&!pick.hovered?"transparent":Qt.alpha(ink,.08)}
  contentItem:Txt{text:pick.displayText;leftPadding:10;font.pixelSize:13}
  indicator:Txt{text:"⌄";x:pick.width-25;y:6;color:sub}
  popup:Popup{onOpened:root.menus++;onClosed:{root.menus--;root.wake()} y:pick.height+4;width:Math.max(200,pick.width);height:Math.min(330,pick.count*40+12);padding:6
   background:Rectangle{color:panel;radius:12;border.color:line}
   contentItem:ListView{clip:true;model:pick.delegateModel;currentIndex:pick.highlightedIndex;ScrollBar.vertical:ScrollBar{}}
  }
  delegate:ItemDelegate{required property int index;required property var modelData;width:pick.popup.width-12;height:40
   background:Rectangle{radius:8;color:parent.hovered||index===pick.currentIndex?Qt.alpha(accent,.15):"transparent"}
   contentItem:Txt{text:modelData;font.pixelSize:13}
  }
 }
 component Setting:RowLayout{
  property string titleText;property string hint
  Layout.fillWidth:true;Layout.preferredHeight:60;spacing:22
  ColumnLayout{Layout.fillWidth:true;spacing:4
   Txt{text:parent.parent.titleText;Layout.fillWidth:true}
   Small{text:parent.parent.hint;Layout.fillWidth:true;wrapMode:Text.Wrap;maximumLineCount:2}
  }
 }
 component Toggle:Switch{
  id:sw;property string field;checked:s[field];onClicked:act(field,checked)
  implicitWidth:46;implicitHeight:30
  indicator:Rectangle{width:44;height:24;radius:12;y:3;color:sw.checked?accent:Qt.alpha(ink,.24)
   Rectangle{radius:9;width:18;height:18;y:3;x:sw.checked?23:3;color:sw.checked?onAccent:ink;Behavior on x{NumberAnimation{duration:140}}}}
 }
 component Scale:RowLayout{
  property string field;property int hi:100;property int low:0
  Slider{id:sl;implicitWidth:185;from:parent.low;to:parent.hi;value:s[parent.field];stepSize:1;onPressedChanged:if(!pressed)act(parent.field,Math.round(value))
   background:Rectangle{x:sl.leftPadding;y:sl.height/2-2;width:sl.availableWidth;height:4;radius:2;color:line;Rectangle{height:4;radius:2;width:sl.visualPosition*parent.width;color:accent}}
   handle:Rectangle{x:sl.leftPadding+sl.visualPosition*(sl.availableWidth-width);y:sl.height/2-7;width:14;height:14;radius:7;color:accent}
  }
  Txt{text:Math.round(sl.value);Layout.preferredWidth:35;color:accent;horizontalAlignment:Text.AlignRight}
 }
 property bool resting:false
 property int menus:0
 property bool canRest:page===0 && s.idleFade && !s.busy && menus===0 && !cloud.visible && !batch.visible && !replaceConfirm.visible && !toast.visible
 function wake(){resting=false;pauseClock.stop();if(canRest)pauseClock.start()}
 onCanRestChanged:if(pauseClock)wake()
 Timer{id:pauseClock;interval:s.idleSeconds*1000;running:root.canRest;onTriggered:{if(root.canRest)root.resting=true}}
 property real fadeLevel:resting?s.idleOpacity/100:1
 Behavior on fadeLevel{NumberAnimation{duration:resting?s.fadeMs:145;easing.type:Easing.InOutQuad}}
 Image{anchors.fill:parent;source:s.bg||"coast.png";fillMode:Image.PreserveAspectCrop;cache:false}
 Rectangle{anchors.fill:parent;opacity:fadeLevel*(page===0?s.shade/100:0.92)
  gradient:Gradient{orientation:Gradient.Horizontal
   GradientStop{position:0;color:light?"#fff9f5ef":"#ff031b36"}
   GradientStop{position:.44;color:light?"#c6fffefa":"#a6052345"}
   GradientStop{position:1;color:light?"#99fffefa":"#3c032451"}
  }}
 Rectangle{anchors.fill:parent;opacity:fadeLevel*(page===0?s.shade/100:0.88)
  gradient:Gradient{
   GradientStop{position:0;color:light?"#88fffcf8":"#61082748"}
   GradientStop{position:.35;color:light?"#88fffcf8":"#57022040"}
   GradientStop{position:1;color:light?"#fffffffa":"#cd041b3f"}
  }}
 Item{id:fore;anchors.fill:parent;opacity:page===0?fadeLevel*s.uiOpacity/100:1
 ColumnLayout{
  x:18;y:42;width:169;height:parent.height-65;spacing:6
  RowLayout{Layout.leftMargin:12;spacing:10
   Row{spacing:3;Repeater{model:[14,26,20,11];Rectangle{width:4;height:modelData;radius:2;y:(26-height)/2;color:accent}}}
   Txt{text:"Sequence";font.pixelSize:21;font.bold:true}
  }
  Item{Layout.preferredHeight:25}
  Repeater{model:6
   ColumnLayout{required property int index;Layout.fillWidth:true;spacing:5
    Small{visible:index===0||index===4;text:index===0?"音乐库":"应用";Layout.leftMargin:13;Layout.topMargin:index===4?22:0;Layout.bottomMargin:7}
    Rectangle{Layout.fillWidth:true;height:45;radius:11;color:page===index?Qt.alpha(accent,.13):nav.containsMouse?line:"transparent"
     Txt{x:15;anchors.verticalCenter:parent.verticalCenter;font.family:"Segoe MDL2 Assets";font.pixelSize:17;color:page===index?accent:sub;text:["\ue80f","\ue8fd","\ue81c","\ue9d2","\ue790","\ue713"][index]}
     Txt{x:49;anchors.verticalCenter:parent.verticalCenter;text:titles[index];color:page===index?accent:ink;font.bold:page===index}
     MouseArea{id:nav;anchors.fill:parent;hoverEnabled:true;cursorShape:Qt.PointingHandCursor;onClicked:page=index}
    }
   }
  }
  Item{Layout.fillHeight:true}
  Rectangle{Layout.fillWidth:true;height:1;color:line}
  RowLayout{Layout.topMargin:12;Layout.leftMargin:8;spacing:9
   Rectangle{width:8;height:8;radius:4;color:s.playing?accent:sub}
   Small{text:s.status;Layout.maximumWidth:146}
  }
  Txt{Layout.leftMargin:8;Layout.maximumWidth:156;text:s.current||"网易云音乐";font.pixelSize:13}
 }
 ColumnLayout{
  x:239;y:40;width:parent.width-273;height:parent.height-63;spacing:18
  RowLayout{Layout.fillWidth:true
   Txt{text:titles[page];font.pixelSize:25;font.bold:true}
   Item{Layout.fillWidth:true}
   Pick{visible:page<4;model:s.names;currentIndex:s.names.indexOf(s.name);onActivated:act("select",currentText)}
   Btn{text:"导入歌单";visible:page<4;onClicked:cloud.open()}
   Btn{text:s.busy?"查看进度":"写入网易云";primary:true;visible:page<4;onClicked:batch.open()}
  }
  Loader{id:screen;Layout.fillHeight:true;Layout.fillWidth:true;sourceComponent:[overview,queueView,historyView,stats,appearance,settings][page]
   onLoaded:fade.restart()
   NumberAnimation{id:fade;target:screen;property:"opacity";from:.3;to:1;duration:180}
  }
 }
 }
 Item{
  anchors.top:parent.top;width:parent.width;height:34;z:20
  opacity:root.fadeLevel
  Rectangle{anchors.fill:parent;height:34;visible:!light
   gradient:Gradient{GradientStop{position:0;color:"#4504152c"}GradientStop{position:1;color:"transparent"}}}
  MouseArea{
   anchors.fill:parent;anchors.rightMargin:buttons.width
   property point origin
   onPressed:function(m){origin=Qt.point(m.x,m.y)}
   onPositionChanged:function(m){if(pressed&&Math.hypot(m.x-origin.x,m.y-origin.y)>3)root.startSystemMove()}
   onDoubleClicked:root.flipSize()
  }
  Row{id:buttons;anchors.right:parent.right
   Repeater{model:3
    Rectangle{
     required property int index
     width:46;height:32
     color:hitTitle.containsMouse?(index===2?"#c42b1c":Qt.alpha(ink,.18)):"transparent"
     Txt{anchors.centerIn:parent;font.family:"Segoe MDL2 Assets";font.pixelSize:11
      text:index===0?"\ue921":index===1?(root.maximized?"\ue923":"\ue922"):"\ue8bb"
      color:hitTitle.containsMouse&&index===2?"white":ink
      style:Text.Raised;styleColor:light?"transparent":"#70001534"}
     MouseArea{id:hitTitle;anchors.fill:parent;hoverEnabled:true
      onClicked:{if(index===0)root.showMinimized();else if(index===1)root.flipSize();else root.close()}}
    }
   }
  }
 }
 Repeater{
  model:root.maximized?0:8
  MouseArea{
   required property int index
   z:22
   readonly property int edge:[Qt.LeftEdge,Qt.RightEdge,Qt.TopEdge,Qt.BottomEdge,Qt.TopEdge|Qt.LeftEdge,Qt.TopEdge|Qt.RightEdge,Qt.BottomEdge|Qt.LeftEdge,Qt.BottomEdge|Qt.RightEdge][index]
   width:index<2?5:index<4?parent.width:7
   height:index<2?parent.height:index<4?4:7
   x:(edge&Qt.RightEdge)?parent.width-width:0
   y:(edge&Qt.BottomEdge)?parent.height-height:0
   cursorShape:index<2?Qt.SizeHorCursor:index<4?Qt.SizeVerCursor:(index===4||index===7)?Qt.SizeFDiagCursor:Qt.SizeBDiagCursor
   onPressed:root.startSystemResize(edge)
  }
 }
 component Tracks:ListView{
  id:list;clip:true;spacing:1;property bool history:false
  ScrollBar.vertical:ScrollBar{}
  delegate:Rectangle{
   required property var modelData;required property int index
   width:list.width;height:45;radius:9;color:ma.containsMouse?line:"transparent"
   RowLayout{anchors.fill:parent;anchors.leftMargin:3;anchors.rightMargin:18;spacing:14
    Small{text:(index+1).toString().padStart(2,'0');Layout.preferredWidth:34}
    Txt{text:modelData.title;Layout.fillWidth:true;color:modelData.id===s.activeId?accent:ink}
    Small{text:modelData.artist;Layout.preferredWidth:list.width*.23}
    Small{text:list.history?modelData.info:modelData.count?modelData.count+" 次":"未收听";Layout.preferredWidth:list.history?140:62;horizontalAlignment:Text.AlignRight}
   }
   MouseArea{id:ma;anchors.fill:parent;hoverEnabled:true;enabled:!list.history;cursorShape:Qt.PointingHandCursor;onClicked:act("send",modelData.id)}
  }
  Small{anchors.centerIn:parent;visible:list.count===0;text:list.history?"尚未记录有效收听":"暂无曲目，请导入队列或开启新一轮"}
 }
 component DialogBox:Popup {
  anchors.centerIn:parent;modal:true;padding:26;width:570
  background:Rectangle{color:panel;radius:20;border.color:line}
  Overlay.modal:Rectangle{color:"#88070b12"}
 }
 DialogBox{id:cloud;height:510
  ColumnLayout{anchors.fill:parent;spacing:12
   Txt{text:"导入歌单";font.pixelSize:21;font.bold:true}
   RowLayout{
    Btn{text:"当前播放队列";onClicked:{cloud.close();act('import')}}
    Btn{text:"读取我的歌单";primary:true;enabled:!s.busy;onClicked:act("account")}
   }
   Small{text:"读取我的歌单将使用原版 BetterPlayList 的网易云本机登录状态。"}
   RowLayout{
    TextField{id:linkField;placeholderText:"公开歌单链接或 ID";color:ink;placeholderTextColor:sub;Layout.fillWidth:true;implicitHeight:40;background:Rectangle{radius:9;color:line}}
    Btn{text:"导入公开歌单";enabled:!s.busy;onClicked:act('public',linkField.text)}
   }
   Small{text:job;Layout.fillWidth:true;color:accent}
   ListView{Layout.fillWidth:true;Layout.fillHeight:true;clip:true;model:s.cloud
    ScrollBar.vertical:ScrollBar{}
    delegate:ItemDelegate{width:ListView.view.width;height:44;enabled:!s.busy
     background:Rectangle{color:parent.hovered?line:"transparent";radius:8}
     contentItem:Txt{text:modelData.name+"   ·   "+modelData.count+" 首"}
     onClicked:act('fetch',modelData.id)
    }}
   Btn{text:"关闭";Layout.alignment:Qt.AlignRight;onClicked:cloud.close()}
  }
 }
 DialogBox{id:batch;height:350
  ColumnLayout{anchors.fill:parent;spacing:13
   Txt{text:"写入网易云  ·  "+s.queue.length+" 首";font.pixelSize:21;font.bold:true}
   Txt{text:"按当前预览顺序写入。请将网易云切到顺序播放。";Layout.fillWidth:true}
   Small{text:"此操作将使用 BetterPlayList 原版 DLL 桥接网易云客户端。仅写入队列不会计为已听。替换会清空现有播放队列并开始播放，不会删除收藏。";wrapMode:Text.Wrap;Layout.fillWidth:true}
   Txt{text:job||"默认保留原队列，插入到当前歌曲之后。";color:accent;wrapMode:Text.Wrap;Layout.fillWidth:true}
   Item{Layout.fillHeight:true}
   RowLayout{
    Btn{text:"关闭";onClicked:batch.close()}
    Item{Layout.fillWidth:true}
    Btn{visible:s.busy;text:"停止写入";onClicked:act('cancel')}
    Btn{visible:!s.busy;text:"替换并播放";onClicked:replaceConfirm.open()}
    Btn{visible:!s.busy;text:"接下来播放";primary:true;onClicked:act('batch','append')}
   }
  }
 }
 DialogBox{id:replaceConfirm;height:170
  ColumnLayout{anchors.fill:parent
   Txt{text:"确定清空网易云播放队列，替换为当前预览？";font.bold:true}
   Row{spacing:12;Btn{text:"取消";onClicked:replaceConfirm.close()}Btn{text:"清空并写入";primary:true;onClicked:{replaceConfirm.close();act('batch','replace')}}}
  }
 }
 Component{id:overview
  ColumnLayout{spacing:16
   Item{Layout.fillWidth:true;Layout.preferredHeight:Math.min(220,screen.height*.335)
    Column{anchors.left:parent.left;anchors.leftMargin:3;anchors.verticalCenter:parent.verticalCenter;spacing:11
     Txt{text:"第 "+s.round+" 轮     /     "+s.total+" 首歌曲";color:sub;font.pixelSize:13}
     Txt{text:s.name||"导入网易云播放队列";width:screen.width-300;font.bold:true;font.pixelSize:30;color:ink}
     Txt{text:"已完成 "+s.done+" 首     ·     剩余 "+(s.total-s.done)+" 首";color:sub;font.pixelSize:13}
     Item{height:3;width:1}
     Row{spacing:10
      Btn{primary:true;text:s.bound?"下一首":"▶   继续播放";onClicked:act(s.bound?"next":"send")}
      Btn{text:"重新洗牌";onClicked:act("shuffle");contentItem:Txt{text:"重新洗牌";color:ink;horizontalAlignment:Text.AlignHCenter}}
      Btn{visible:s.bound;text:"停止接管";onClicked:act("stop");contentItem:Txt{text:"停止接管";color:ink;horizontalAlignment:Text.AlignHCenter}}
     }
    }
    Item{width:138;height:138;anchors.right:parent.right;anchors.rightMargin:22;anchors.verticalCenter:parent.verticalCenter
     Canvas{id:ring;anchors.fill:parent;property real fraction:s.total?s.done/s.total:0;onFractionChanged:requestPaint()
      onPaint:{let c=getContext("2d");c.reset();c.lineWidth=6;c.lineCap="round";for(let j=0;j<2;++j){c.beginPath();c.arc(69,69,62,-Math.PI/2,Math.PI*2*(j?fraction:1)-Math.PI/2);c.strokeStyle=j?"#baf5ff":"#58ffffff";c.stroke()}}}
     Column{anchors.centerIn:parent;spacing:4
      Txt{text:(ring.fraction*100).toFixed(1)+"%";color:ink;font.pixelSize:24;font.bold:true;anchors.horizontalCenter:parent.horizontalCenter}
      Small{text:"本轮进度";color:ink;anchors.horizontalCenter:parent.horizontalCenter}}
    }
   }
   Rectangle{Layout.fillWidth:true;height:1;color:Qt.alpha(ink,.31)}
   Item{Layout.fillWidth:true;Layout.preferredHeight:65
    Setting{anchors.fill:parent;anchors.margins:3;titleText:"播放模式";hint:notes[s.mode]
     Pick{model:s.modes;currentIndex:s.mode;onActivated:act("mode",currentIndex)}
    }
   }
   Rectangle{Layout.fillWidth:true;height:1;color:Qt.alpha(ink,.31)}
   Item{Layout.fillWidth:true;Layout.fillHeight:true
    ColumnLayout{anchors.fill:parent;anchors.margins:0
     RowLayout{Layout.fillWidth:true;Txt{text:"接下来播放";font.pixelSize:17;font.bold:true;Layout.leftMargin:3}
      Item{Layout.fillWidth:true}
      Small{text:s.bound?"已接管 · "+s.status:"点击曲目在网易云播放"}
      Btn{text:"全部  ›";onClicked:page=1}
     }
     Tracks{Layout.fillWidth:true;Layout.fillHeight:true;model:s.queue}
    }
   }
  }
 }
 Component{id:queueView
  ColumnLayout{spacing:15
   RowLayout{Txt{text:"待播放  ·  "+s.queue.length+" 首"}Item{Layout.fillWidth:true}Btn{text:"新一轮";onClicked:confirm.open()}Btn{text:"重新洗牌";onClicked:act('shuffle')}}
   Tracks{Layout.fillWidth:true;Layout.fillHeight:true;model:s.queue}
  }
 }
 Component{id:historyView
  ColumnLayout{Small{text:"本机最近 500 条记录  ·  音频估算模式下，静音或无法识别的曲目可能漏记。"}
   Tracks{Layout.fillWidth:true;Layout.fillHeight:true;model:s.history;history:true}}
 }
 Component{id:stats
  ColumnLayout{spacing:18
   RowLayout{spacing:14;Layout.fillWidth:true
    Repeater{model:["累计收听","已听歌曲","从未收听","覆盖率"]
     Card{Layout.fillWidth:true;Layout.preferredWidth:100;Layout.preferredHeight:118
      Column{anchors.centerIn:parent;spacing:10;Small{text:modelData}
       Txt{text:[s.plays,s.heard,s.total-s.heard,(s.total?100*s.heard/s.total:0).toFixed(1)+"%"][index];font.pixelSize:26;color:accent;font.bold:true}}}}
   }
   Small{text:"仅统计本机开始记录后，当前歌单内的有效收听。"}
   Txt{text:"最少收听";font.pixelSize:18;font.bold:true}
   Tracks{Layout.fillWidth:true;Layout.fillHeight:true;model:s.rows.slice().sort((a,b)=>a.count-b.count||a.last-b.last)}
  }
 }
 component Sheet:ScrollView {id:sheet;clip:true;contentWidth:availableWidth;ScrollBar.horizontal.policy:ScrollBar.AlwaysOff}
 Component{id:appearance
  Sheet{ColumnLayout{width:parent.width-14;spacing:12
   Card{Layout.fillWidth:true;Layout.preferredHeight:155
    Image{anchors.fill:parent;source:s.bg||"coast.png";fillMode:Image.PreserveAspectCrop}
    Row{anchors.bottom:parent.bottom;anchors.left:parent.left;anchors.margins:18;spacing:10
     Btn{text:"选择背景图片";primary:true;onClicked:act('image')}
     Btn{text:"恢复默认";onClicked:act('clear')}
    }}
   Setting{titleText:"概览界面不透明度 · %";hint:"降低数值可淡化文字与控件。设置页始终可见。";Scale{field:"uiOpacity";low:30}}
   Setting{titleText:"闲置自动淡化";hint:"只在概览生效。移动鼠标或按键可恢复，写入时保持显示。";Toggle{field:"idleFade"}}
   Setting{visible:s.idleFade;titleText:"等待时间 · 秒";hint:"最后一次操作后多久开始淡化。";Scale{field:"idleSeconds";low:2;hi:60}}
   Setting{visible:s.idleFade;titleText:"闲置时保留 · %";hint:"设为 0 可完全隐藏控件和遮罩。";Scale{field:"idleOpacity";hi:80}}
   Setting{visible:s.idleFade;titleText:"淡出时间 · 毫秒";hint:"数值越大，过渡越慢。";Scale{field:"fadeMs";low:100;hi:1500}}
   Setting{titleText:"界面主题";hint:"切换背景、文字和面板配色。"
    Pick{model:["深海","月白","暮紫"];currentIndex:s.theme;onActivated:act('theme',currentIndex)}}
   Setting{titleText:"强调色";hint:"自动取色会参考本地背景图片。"
    Rectangle{radius:13;width:26;height:26;color:accent}Btn{text:"自动取色";onClicked:act('default')}Btn{text:"自定义";onClicked:act('accent')}}
   Setting{titleText:"背景模糊";hint:"选择图片后生效，向右拖动可柔化细节。";Scale{field:"blur";hi:42}}
   Setting{titleText:"背景遮罩";hint:"提高遮罩强度，让文字更容易阅读。";Scale{field:"shade";low:15}}
   Small{text:"图片保存在本机，支持 JPG、PNG、WebP 和 BMP。"}
  }}
 }
 Component{id:settings
  Sheet{ColumnLayout{width:parent.width-16;spacing:9
   Txt{text:"网易云音乐";font.bold:true;font.pixelSize:18;color:accent}
   Setting{titleText:"客户端路径";hint:s.path||"尚未找到网易云音乐";Btn{text:"浏览";onClicked:act('path')}Btn{text:"打开网易云";onClicked:act('launch')}}
   Setting{titleText:"启动联动";hint:"跟随和双向模式会添加当前用户登录启动项，后台等待网易云。切回独立启动可取消。"
    Pick{model:["独立启动","跟随网易云","同时打开网易云","双向联动"];currentIndex:s.link;onActivated:act('link',currentIndex)}}
   Setting{visible:s.link===1||s.link===3;titleText:"跟随时显示主窗口";hint:"网易云启动时打开 Sequence。关闭此项只恢复托盘图标。";Toggle{field:"showOnFollow"}}
   Setting{titleText:"同步退出";hint:"跟随模式下网易云退出后隐藏 Sequence，保留监听。托盘菜单完全退出会停止监听。";Toggle{field:"sync"}}
   Setting{titleText:"关闭到托盘";hint:"关闭窗口后继续记录。可从托盘菜单完全退出。";Toggle{field:"tray"}}
   Setting{titleText:"连接后自动播放";hint:"检测到网易云启动且没有播放时，自动请求队列第一首。";Toggle{field:"auto"}}
   Setting{titleText:"自动接续";hint:"接近曲尾并检测到切歌时尝试接续。音频估算可能有偏差，未接续时可点下一首。";Toggle{field:"follow"}}
   Rectangle{Layout.fillWidth:true;height:1;color:line}
   Txt{text:"播放偏好";font.bold:true;font.pixelSize:18;color:accent}
   Setting{titleText:"收听判定 · 秒";hint:"实际播放达到设定秒数或歌曲的一半，即计为听过。";Scale{field:"threshold";low:5;hi:120}}
   Setting{titleText:"自动轮换";hint:"全量随机完成后，自动生成下一轮。";Toggle{field:"repeat"}}
   Setting{titleText:"跳过计入进度";hint:"在 Sequence 点击下一首时，将未听完的歌计入本轮进度。";Toggle{field:"skip"}}
   Setting{titleText:"播放冷却 · 首";hint:"重新排列时，将最近听过的歌曲后置。自由随机不受影响。";Scale{field:"cool";hi:500}}
   Setting{titleText:"歌手间隔 · 首";hint:"尽量避免同一歌手连续出现。设为 0 即关闭。";Scale{field:"gap";hi:12}}
   Setting{titleText:"全局去重";hint:"冷却范围包含其他歌单的收听记录。";Toggle{field:"globalCool"}}
   Setting{titleText:"新增歌曲优先";hint:"更新歌单后，七天内新增的歌曲更容易排到前面。";Toggle{field:"newFirst"}}
   Setting{titleText:"本地数据";hint:"包括收听记录、歌单、背景和设置。";Btn{text:"打开文件夹";onClicked:act('folder')}}
  }}
 }
 Popup{id:confirm;anchors.centerIn:parent;modal:true;padding:24;background:Rectangle{radius:16;color:panel}
  Column{spacing:18;Txt{text:"开启新一轮？当前进度将重置，累计记录会保留。"}Row{spacing:16;Btn{text:"取消";onClicked:confirm.close()}Btn{text:"确认";primary:true;onClicked:{act('reset');confirm.close()}}}}}
 Rectangle{id:toast;visible:false;anchors.horizontalCenter:parent.horizontalCenter;anchors.bottom:parent.bottom;anchors.bottomMargin:38;color:accent;radius:12;width:msg.width+42;height:52
  Txt{id:msg;anchors.centerIn:parent;color:onAccent}
  Timer{id:hideToast;interval:4200;onTriggered:toast.visible=false}}
 property string job:""
 Connections{target:backend;function onProgress(t){job=t} function onNotice(t){msg.text=t;toast.visible=true;hideToast.restart()}}
}



