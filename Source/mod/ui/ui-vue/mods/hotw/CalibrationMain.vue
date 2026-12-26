<!--
Hands on the Wheel (HOTW)
Copyright (c) 2026 1Matzh. All rights reserved.
Unauthorized copying, modification, redistribution, reuse or sale is prohibited.
Written permission from 1Matzh is required. See LICENSE or hotw/code-license.txt.
-->
<template>
  <section ref="panel" class="hotw-panel" :class="{'hotw-controller':controller,'hotw-expanded':expanded,'hotw-two-columns':twoColumns}" @ui_nav.capture="captureTabs" v-bng-scoped-nav="{scopeId:'hotw-settings',activateOnMount:true,trapPolicy:'controller-only',bubbleWhitelistEvents:['tab_l','tab_r','menu'],canDeactivate:()=>!editing}" v-bng-on-ui-nav:subtab_l,subtab_r="controllerTab" v-bng-on-ui-nav:back="controllerBack" :aria-busy="navigationBusy || updating">
    <div class="hotw-navigation">
    <header class="hotw-header">
      <h2>{{t("Hands on the Wheel")}}</h2>
      <span class="hotw-version" :aria-label="t(&quot;Mod version&quot;)">v1.0.2</span>
      <div class="hotw-header-actions">
        <button type="button" class="hotw-header-action hotw-expand" v-bng-on-ui-nav:ok.asMouse.focusRequired
          :aria-label="t(expanded ? 'Collapse menu' : 'Expand menu')" :title="t(expanded ? 'Collapse menu' : 'Expand menu')"
          :aria-expanded="expanded" :disabled="navigationBusy" @click="expanded=!expanded">
          <HotwIcon :name="expanded ? 'collapse-panel' : 'expand-panel'" />
        </button>
        <button v-if="props.closeMenu" type="button" class="hotw-header-action hotw-close"
          v-bng-on-ui-nav:ok.asMouse.focusRequired :aria-label="t('Close')" :title="t('Close')" @click="props.closeMenu">
          <HotwIcon name="close" />
        </button>
      </div>
    </header>

    <div class="hotw-tab-navigation">
    <span class="hotw-tab-hint" :class="{'is-disabled':navigationBusy}" aria-hidden="true"><BngBinding v-if="controller" ui-event="subtab_l" controller /><HotwIcon v-else name="key-q" /></span>
    <nav ref="tabList" class="hotw-tabs" role="tablist" :aria-label="t(&quot;Hands on the Wheel settings. Q: previous tab. E: next tab.&quot;)" aria-keyshortcuts="Q E" @keydown="tabKeys">
      <button v-for="item in tabs" :key="item.value" type="button" role="tab" v-bng-on-ui-nav:ok.asMouse.focusRequired :data-hotw-tab="item.value" :disabled="tabDisabled(item.value)" :class="{active:tab===item.value}" :aria-selected="tab===item.value" :tabindex="tab===item.value?0:-1" @click="selectTab(item.value)">
        <span>{{t(item.label)}}</span>
      </button>
    </nav>
    <span class="hotw-tab-hint" :class="{'is-disabled':navigationBusy}" aria-hidden="true"><BngBinding v-if="controller" ui-event="subtab_r" controller /><HotwIcon v-else name="key-e" /></span>
    </div>
    <div v-if="menuPlayers.length" class="hotw-menu-players" role="group" :aria-label="t('Choose a player')">
      <button v-for="player in menuPlayers" :key="player.player" type="button" v-bng-on-ui-nav:ok.asMouse.focusRequired
        :aria-pressed="menuPlayer===player.player" :disabled="editing || navigationBusy"
        :style="{'--player-color':playerColor(player)}" @click="chooseMenuPlayer(player.player)">
        <BngIcon v-if="icons[player.icon]" :type="icons[player.icon]" aria-hidden="true" />
        <HotwIcon v-else name="character" aria-hidden="true" />
        <span>{{player.label || t('Player {number}',{number:player.player+1})}}</span>
      </button>
    </div>
    <nav v-if="sections.length" class="hotw-section-links" :aria-label="t(&quot;Sections in this tab&quot;)">
      <button v-for="section in sections" :key="section.id" type="button" v-bng-on-ui-nav:ok.asMouse.focusRequired :aria-current="activeSection===section.id?'location':undefined" :class="{active:activeSection===section.id}" :aria-label="section.label" @click="goToSection(section.id)"><HotwIcon :name="section.icon" /></button>
    </nav>
    </div>

    <div ref="content" class="hotw-scroll" :class="{'hotw-split-content':splitContent}" :style="splitContent && footerHeight ? {'--hotw-footer-space':`${footerHeight+10}px`} : undefined" v-bng-ui-nav-scroll.force="!splitContent" @scroll.capture.passive="updateSection" @wheel.passive="cancelSectionJump" @pointerdown="cancelSectionJump" @keydown="cancelSectionJump">

    <div :key="menuPlayer" class="hotw-player-content" :inert="playerLoading">
    <p v-if="!state.available && tab==='arms'" class="hotw-empty">{{t(message || 'Enter a vehicle to adjust the driver.')}}</p>

    <LeverCalibration ref="leverEditor" :confirm-reset="confirmReset" v-show="tab==='hands' && handTarget==='lever'" :disabled="actionBusy || sizeBusy || finishingHands || targetBusy" :target-only="Boolean(targetOnly.lever)" @edit-target="beginTargetOnly('lever')" @busy="leverBusy=$event" @status="leverStatus=$event">
      <template #placement><div class="hotw-options"><PlacementRow /></div><ScaleControl scope="hands" :active="tab==='hands' && handTarget==='lever'" :disabled="locked || leverBusy" @busy="sizeBusy=$event" /></template>
      <template v-if="splitContent && tab==='hands' && handTarget==='lever'" #tail><SupportProject :busy="supportBusy" @copy="copySupport" /></template>
    </LeverCalibration>
    <LeverCalibration kind="handbrake" ref="handbrakeEditor" :confirm-reset="confirmReset" v-show="tab==='hands' && handTarget==='handbrake'" :disabled="actionBusy || sizeBusy || finishingHands || targetBusy" :target-only="Boolean(targetOnly.handbrake)" @edit-target="beginTargetOnly('handbrake')" @busy="handbrakeBusy=$event" @status="handbrakeStatus=$event">
      <template #placement><div class="hotw-options"><PlacementRow /></div><ScaleControl scope="hands" :active="tab==='hands' && handTarget==='handbrake'" :disabled="locked || handbrakeBusy" @busy="sizeBusy=$event" /></template>
      <template v-if="splitContent && tab==='hands' && handTarget==='handbrake'" #tail><SupportProject :busy="supportBusy" @copy="copySupport" /></template>
    </LeverCalibration>
    <LeverCalibration kind="horn" ref="hornEditor" :confirm-reset="confirmReset" v-show="tab==='hands' && handTarget==='horn'" :disabled="actionBusy || sizeBusy || finishingHands || targetBusy" :target-only="Boolean(targetOnly.horn)" @edit-target="beginTargetOnly('horn')" @busy="hornBusy=$event" @status="hornStatus=$event">
      <template #placement><div class="hotw-options"><PlacementRow /></div><ScaleControl scope="hands" :active="tab==='hands' && handTarget==='horn'" :disabled="locked || hornBusy" @busy="sizeBusy=$event" /></template>
      <template v-if="splitContent && tab==='hands' && handTarget==='horn'" #tail><SupportProject :busy="supportBusy" @copy="copySupport" /></template>
    </LeverCalibration>
    <div v-show="tab==='hands' && handTarget==='wheel'" class="hotw-body hotw-editor-layout">
      <div class="hotw-editor-primary">
        <p v-if="!state.available" class="hotw-empty">{{t(message || 'Enter a vehicle to adjust the driver.')}}</p>
        <h3 class="hotw-section-title" data-hotw-section="position" tabindex="-1" :data-hotw-icon="activeMode==='position'?'move':'rotate'"><HotwIcon :name="activeMode==='position'?'move':'rotate'" /><span>{{t(activeMode==='position'?'Position':'Rotation')}}</span></h3>
        <div class="hotw-setting hotw-placement-card">
          <div class="hotw-edit-toggle">
            <SettingRow icon="edit" :title="t(&quot;Editing mode&quot;)" :description="t(&quot;Turn on to adjust the hand position.&quot;)" switch-row><BngSwitch :model-value="Boolean(session || targetOnly.wheel)" :disabled="locked || !interfaceSettings.general.enabled" :aria-label="t(&quot;Enable editing&quot;)" @update:model-value="setEditing" /></SettingRow>
          </div>
          <div class="hotw-setting-copy" :class="{'hotw-disabled':!session||actionBusy||sizeBusy}"><strong>{{t("Adjustment")}}</strong><span>{{t('Drag the grid in any direction. Use the slider for {axis}.',{axis:t((activeMode==='position'?'depth':'twist')==='depth'?'Depth':'Twist')})}}</span></div>
          <div class="hotw-editor" :class="{'hotw-disabled':!session||actionBusy||sizeBusy}">
            <div class="hotw-grid-wrap"><HotwStickSurface ref="wheelGrid" class="hotw-grid" :disabled="!session||actionBusy||sizeBusy" @move="stickMove" @finish="flushSoon" :tabindex="!session || actionBusy || sizeBusy ? -1 : 0" :aria-disabled="!session || actionBusy || sizeBusy" role="group" :aria-label="t(&quot;Hand placement grid&quot;)" @keydown="keyDown" @pointerdown="startGrid" @pointermove="moveGrid" @pointerup="endGrid" @pointercancel="endGrid" @lostpointercapture="endGrid"><span class="hotw-point" :style="dotStyle"></span></HotwStickSurface><div class="hotw-readout"><span>{{t("Horizontal")}} <b>{{t(format(activeVector[activeAxes[0]]))}}</b></span><span>{{t("Vertical")}} <b>{{t(format(activeVector[activeAxes[1]]))}}</b></span></div></div>
            <HotwAxes :vector="activeVector" :axes="activeAxes" :directions="activeDirections" :extent="activeExtent" :step="activeStep" :rotation="activeMode==='rotation'" :disabled="!session||actionBusy||sizeBusy||dragging" :format="format" :label="t(&quot;Placement&quot;)" @axis="axisInput" @change="flushSoon" />
          </div>
        </div>

      </div>
      <div class="hotw-editor-options" v-bng-ui-nav-scroll.force="splitContent && tab==='hands' && handTarget==='wheel'">
        <h3 class="hotw-section-title" data-hotw-section="setup" tabindex="-1" data-hotw-icon="settings"><HotwIcon name="settings" /><span>{{t("Setup")}}</span></h3>
        <div class="hotw-options"><PlacementRow /></div>
        <ScaleControl scope="hands" :active="tab==='hands' && handTarget==='wheel'" :disabled="locked" @busy="sizeBusy=$event" />
        <fieldset class="hotw-options" :disabled="locked || !(session || targetOnly.wheel)" :class="{'hotw-disabled':locked || !(session || targetOnly.wheel)}">
          <SettingRow icon="hand" :title="t(&quot;Editing hand&quot;)" :description="t(&quot;Select the hand you want to place.&quot;)"><HotwSelect v-model="side" :options="handOptions" :config="selectConfig" :disabled="locked || !(session || targetOnly.wheel)" :aria-label="t(&quot;Editing hand&quot;)" /></SettingRow>
          <div class="hotw-setting hotw-range-row" bng-nav-priority-container><div class="hotw-setting-copy"><strong><HotwIcon name="hand" />{{t("Hand closure")}}</strong><span>{{t("Open or close the selected hand.")}}</span></div><div class="hotw-range"><HotwSlider :model-value="Math.round((draft[side].closure||0)*100)" min="-100" max="100" step="1" :disabled="locked || !session" :aria-label="t(&quot;Wheel hand closure&quot;)" @update:model-value="handClosureInput" @change="flushSoon" /><output>{{t(Math.round((draft[side].closure||0)*100))}}%</output></div></div>
          <SettingRow icon="move" :title="t(&quot;Edit mode&quot;)" :description="t(&quot;Move the hand or adjust its angle.&quot;)"><HotwSelect v-model="mode" :options="modeOptions" :config="selectConfig" :disabled="locked || !session" :aria-label="t(&quot;Edit mode&quot;)" /></SettingRow>
          <SettingRow icon="fine" :title="t(&quot;Fine adjustment&quot;)" :description="t(&quot;Reduce movement for precision.&quot;)" switch-row><BngSwitch v-model="fine" :disabled="locked || !session" :aria-label="t(&quot;Fine adjustment&quot;)" /></SettingRow>
        </fieldset>

        <SupportProject v-if="splitContent && tab==='hands' && handTarget==='wheel'" :busy="supportBusy" @copy="copySupport" />
      </div>
    </div>

    <div v-if="state.available && tab==='arms'" class="hotw-body hotw-editor-layout">
      <div class="hotw-editor-primary">
        <h3 class="hotw-section-title" data-hotw-section="position" tabindex="-1" :data-hotw-icon="activeMode==='position'?'move':'rotate'"><HotwIcon :name="activeMode==='position'?'move':'rotate'" /><span>{{t(activeMode==='position'?'Position':'Rotation')}}</span></h3>
        <div class="hotw-setting hotw-placement-card">
          <div class="hotw-edit-toggle">
            <SettingRow icon="edit" :title="t(&quot;Editing mode&quot;)" :description="t(&quot;Turn on to adjust the body position.&quot;)" switch-row><BngSwitch :model-value="Boolean(session)" :disabled="locked" :aria-label="t(&quot;Enable editing&quot;)" @update:model-value="setEditing" /></SettingRow>
          </div>
          <div class="hotw-setting-copy" :class="{'hotw-disabled':!session||actionBusy||sizeBusy}"><strong>{{t("Adjustment")}}</strong><span>{{t('Drag the grid in any direction. Use the slider for {axis}.',{axis:t((activeMode==='position'?'depth':'twist')==='depth'?'Depth':'Twist')})}}</span></div>
          <div class="hotw-editor" :class="{'hotw-disabled':!session||actionBusy||sizeBusy}">
            <div class="hotw-grid-wrap"><HotwStickSurface ref="bodyGrid" class="hotw-grid" :disabled="!session||actionBusy||sizeBusy" @move="stickMove" @finish="flushSoon" :tabindex="!session || actionBusy || sizeBusy ? -1 : 0" :aria-disabled="!session || actionBusy || sizeBusy" role="group" :aria-label="t(&quot;Body placement grid&quot;)" @keydown="keyDown" @pointerdown="startGrid" @pointermove="moveGrid" @pointerup="endGrid" @pointercancel="endGrid" @lostpointercapture="endGrid"><span class="hotw-point" :style="dotStyle"></span></HotwStickSurface><div class="hotw-readout"><span>{{t("Horizontal")}} <b>{{t(format(activeVector[activeAxes[0]]))}}</b></span><span>{{t("Vertical")}} <b>{{t(format(activeVector[activeAxes[1]]))}}</b></span></div></div>
            <HotwAxes :vector="activeVector" :axes="activeAxes" :directions="activeDirections" :extent="activeExtent" :step="activeStep" :rotation="activeMode==='rotation'" :disabled="!session||actionBusy||sizeBusy||dragging" :format="format" :label="t(&quot;Placement&quot;)" @axis="axisInput" @change="flushSoon" />
          </div>
        </div>

      </div>
      <div class="hotw-editor-options" v-bng-ui-nav-scroll.force="splitContent">
        <h3 class="hotw-section-title" data-hotw-section="setup" tabindex="-1" data-hotw-icon="settings"><HotwIcon name="settings" /><span>{{t("Setup")}}</span></h3>
        <ScaleControl scope="body" :active="tab==='arms'" :disabled="locked" @busy="sizeBusy=$event" />
        <fieldset class="hotw-options" :disabled="locked || !session" :class="{'hotw-disabled':locked || !session}">
          <SettingRow icon="move" :title="t(&quot;Edit mode&quot;)" :description="t(&quot;Move or rotate the seated driver before adjusting the hands.&quot;)"><HotwSelect v-model="armMode" :options="modeOptions" :config="selectConfig" :disabled="locked || !session" :aria-label="t(&quot;Body edit mode&quot;)" /></SettingRow>
          <SettingRow icon="fine" :title="t(&quot;Fine adjustment&quot;)" :description="t(&quot;Use smaller movement steps.&quot;)" switch-row><BngSwitch v-model="armFine" :disabled="locked || !session" :aria-label="t(&quot;Fine body adjustment&quot;)" /></SettingRow>
        </fieldset>

        <h3 class="hotw-section-title" data-hotw-section="posture" tabindex="-1" data-hotw-icon="posture"><HotwIcon name="posture" /><span>{{t("Arm posture")}}</span></h3>
        <fieldset class="hotw-options" :disabled="locked" :class="{'hotw-disabled':locked}">
          <div class="hotw-setting hotw-range-row" bng-nav-priority-container>
            <div class="hotw-setting-copy"><strong><HotwIcon name="elbow-width" />{{t("Elbow width")}}</strong><span>{{t("Positive values spread both elbows outward; negative values bring them inward. Shoulders and hands stay in place. Choose a value, then Apply.")}}</span></div>
            <div class="hotw-bend-controls"><div class="hotw-range"><HotwSlider :value="widthDraft"  min="-0.25" max="0.25" step="0.01" :disabled="locked" :aria-label="t(&quot;Elbow width&quot;)" @input="widthInput" /><output>{{t(Math.round(widthDraft*100))}}%</output></div><BngButton :accent="ACCENTS.secondary" :disabled="locked || !widthPending" :aria-label="t(&quot;Apply elbow width&quot;)" @click="applyWidth">{{t("Apply")}}</BngButton><span v-if="widthPending && session" class="hotw-bend-notice" role="status">{{t("Apply this value before saving.")}}</span></div>
          </div>
          <SettingRow icon="elbow-bend" :title="t(&quot;Natural elbows&quot;)" :description="t(&quot;Keep a bend when the wheel is far from the driver.&quot;)" switch-row><BngSwitch v-model="draft.arms.natural" :disabled="locked" :aria-label="t(&quot;Natural elbows&quot;)" @update:model-value="armOptionChanged" /></SettingRow>
          <div class="hotw-setting hotw-range-row" bng-nav-priority-container :class="{'hotw-disabled':!draft.arms.natural}">
            <div class="hotw-setting-copy"><strong><HotwIcon name="elbow-bend" />{{t("Elbow bend")}}</strong><span>{{t("Negative values move the shoulders farther from the wheel; higher values move them closer. Limited by arm reach. Choose a value, then Apply.")}}</span></div>
            <div class="hotw-bend-controls"><div class="hotw-range"><HotwSlider :value="bendDraft"  min="-0.25" max="0.25" step="0.01" :disabled="!draft.arms.natural || locked" :aria-label="t(&quot;Elbow bend&quot;)" @input="bendInput" /><output>{{t(Math.round(bendDraft*100))}}%</output></div><BngButton :accent="ACCENTS.secondary" :disabled="locked || !draft.arms.natural || !bendPending" :aria-label="t(&quot;Apply elbow bend&quot;)" @click="applyBend">{{t("Apply")}}</BngButton><span v-if="bendPending && session" class="hotw-bend-notice" role="status">{{t("Apply this value before saving.")}}</span></div>
          </div>
        </fieldset>




        <h3 class="hotw-section-title" data-hotw-section="legs" tabindex="-1" data-hotw-icon="leg-posture"><HotwIcon name="leg-posture" /><span>{{t("Leg posture")}}</span></h3>
        <fieldset class="hotw-options" :disabled="locked" :class="{'hotw-disabled':locked}">
          <div class="hotw-setting hotw-range-row" bng-nav-priority-container>
            <div class="hotw-setting-copy"><strong><HotwIcon name="leg-extension" />{{t("Leg extension")}}</strong><span>{{t("Allow extra reach toward the pedals. Choose a value, then Apply.")}}</span></div>
            <div class="hotw-bend-controls"><div class="hotw-range"><HotwSlider :value="extensionDraft" min="0" max="1" step="0.01" :disabled="locked" :aria-label="t(&quot;Leg extension&quot;)" @input="extensionInput" /><output>{{t(Math.round(extensionDraft*100))}}%</output></div><BngButton :accent="ACCENTS.secondary" :disabled="locked || !extensionPending" :aria-label="t(&quot;Apply leg extension&quot;)" @click="applyExtension">{{t("Apply")}}</BngButton><span v-if="extensionPending && session" class="hotw-bend-notice" role="status">{{t("Apply this value before saving.")}}</span></div>
          </div>
        </fieldset>

        <SupportProject v-if="splitContent" :busy="supportBusy" @copy="copySupport" />
      </div>
    </div>

    <FeetCalibration :footer-target="editorActions" :confirm-reset="confirmReset" v-show="tab==='feet' && !session && !actionBusy" :active="tab==='feet' && !session && !actionBusy" @busy="feetBusy=$event" @editing="footEditing=$event">
      <template v-if="splitContent && tab==='feet'" #tail><SupportProject :busy="supportBusy" @copy="copySupport" /></template>
    </FeetCalibration>
    <CharacterPanel v-if="tab==='character'" :confirm-reset="confirmReset" :disabled="Boolean(session) || actionBusy || playerLoading" @busy="characterBusy=$event" @passenger-state="acceptPassengerLinks">
      <template #settings>
      <h3 class="hotw-section-title" data-hotw-section="visibility" tabindex="-1" data-hotw-icon="eye"><HotwIcon name="eye" /><span>{{t("Visibility")}}</span></h3>
      <fieldset class="hotw-options">
        <SettingRow icon="hand" :title="t(&quot;Hands&quot;)" :description="t(&quot;Show or hide the gloves.&quot;)" passenger="visibility.hands" switch-row><BngSwitch v-model="interfaceSettings.visibility.hands" :aria-label="t(&quot;Show hands&quot;)" @update:model-value="interfaceChanged" /></SettingRow>
        <SettingRow icon="arm" :title="t(&quot;Arms&quot;)" :description="t(&quot;Show or hide the sleeves and arms.&quot;)" passenger="visibility.arms" switch-row><BngSwitch v-model="interfaceSettings.visibility.arms" :aria-label="t(&quot;Show arms&quot;)" @update:model-value="interfaceChanged" /></SettingRow>
        <SettingRow icon="body" :title="t(&quot;Upper body&quot;)" :description="t(&quot;Show or hide the torso.&quot;)" passenger="visibility.upperBody" switch-row><BngSwitch v-model="interfaceSettings.visibility.upperBody" :aria-label="t(&quot;Show upper body&quot;)" @update:model-value="interfaceChanged" /></SettingRow>
        <SettingRow icon="feet" :title="t(&quot;Lower body&quot;)" :description="t(&quot;Show or hide the legs and shoes.&quot;)" passenger="visibility.lowerBody" switch-row><BngSwitch v-model="interfaceSettings.visibility.lowerBody" :aria-label="t(&quot;Show lower body&quot;)" @update:model-value="interfaceChanged" /></SettingRow>
        <SettingRow icon="head" :title="t(&quot;Head&quot;)" :description="t(&quot;Show the head and helmet in external cameras. Hidden automatically in the driver camera.&quot;)" passenger="visibility.head" switch-row><BngSwitch v-model="interfaceSettings.visibility.head" :aria-label="t(&quot;Show head&quot;)" @update:model-value="interfaceChanged" /></SettingRow>
      </fieldset>

      <h3 class="hotw-section-title" data-hotw-section="animation" tabindex="-1" data-hotw-icon="animation"><HotwIcon name="animation" /><span>{{t("Animation")}}</span></h3>
      <section class="hotw-animation-group" :aria-label="t(&quot;Head animation&quot;)">
      <h4 class="hotw-group-title"><HotwIcon name="head" />{{t("Head")}}</h4>
      <fieldset class="hotw-options">
        <SettingRow icon="head" :title="t(&quot;Head physics&quot;)" :description="t(&quot;React to vehicle movement.&quot;)" passenger="animation.headPhysics" switch-row><BngSwitch v-model="interfaceSettings.animation.headPhysics" :aria-label="t(&quot;Enable head physics&quot;)" @update:model-value="interfaceChanged" /></SettingRow>
        <SettingRow icon="head-straight" :title="t(&quot;Look straight ahead&quot;)" :description="t(&quot;Keep the head upright and level with the vehicle.&quot;)" passenger="animation.headStraight" switch-row><BngSwitch v-model="interfaceSettings.animation.headStraight" :aria-label="t(&quot;Look straight ahead&quot;)" @update:model-value="interfaceChanged" /></SettingRow>
        <SettingRow icon="camera" :title="t(&quot;Head follows camera&quot;)" :description="t(&quot;Look toward the camera&#x27;s position. With Look straight ahead on, the head only turns sideways.&quot;)" passenger="animation.headMovement" switch-row><BngSwitch v-model="interfaceSettings.animation.headMovement" :aria-label="t(&quot;Head follows camera&quot;)" @update:model-value="interfaceChanged" /></SettingRow>
        <SettingRow icon="camera" :title="t(&quot;Follow first-person view&quot;)" :description="t(&quot;Turn the driver&#x27;s head and eyes in the direction you look from the driver camera.&quot;)" switch-row><BngSwitch v-model="interfaceSettings.animation.headView" :aria-label="t(&quot;Follow first-person view&quot;)" @update:model-value="interfaceChanged" /></SettingRow>
        <SettingRow icon="camera" :title="t('Anchor driver camera to head')" :description="t('More immersive. Turn off if you feel motion sick or prefer the original camera position.')" bold-description switch-row><BngSwitch v-model="interfaceSettings.animation.cameraAtHead" :aria-label="t('Anchor driver camera to head')" @update:model-value="interfaceChanged" /></SettingRow>
        <SettingRow icon="eye" :title="t(&quot;Eye animation&quot;)" :description="t(&quot;Animate subtle eye movements and follow the camera when enabled. Turn off to keep the eyes looking straight ahead.&quot;)" passenger="animation.eyes" switch-row><BngSwitch v-model="interfaceSettings.animation.eyes" :aria-label="t(&quot;Enable eye animation&quot;)" @update:model-value="interfaceChanged" /></SettingRow>
        <div class="hotw-setting hotw-range-row" bng-nav-priority-container>
          <div class="hotw-setting-copy"><strong><HotwIcon name="head-tilt" />{{t("Head tilt")}}</strong><span>{{t("Look down or up.")}}</span></div>
          <div class="hotw-option-controls hotw-range-target"><div class="hotw-range"><HotwSlider v-model.number="interfaceSettings.animation.headTilt"  min="-30" max="30" step="1" :aria-label="t(&quot;Head tilt&quot;)" @change="interfaceChanged" /><output>{{t(interfaceSettings.animation.headTilt>0?'+':'')}}{{t(interfaceSettings.animation.headTilt)}}&#176;</output></div><PassengerToggle :model-value="passengerLinks.animation.headTilt" :label="t(&quot;Apply Head tilt to passengers&quot;)" :busy="passengerLinkPending==='animation.headTilt'" @update:model-value="value=>changePassengerLink('animation.headTilt',value)" /></div>
        </div>
      </fieldset>
      <div class="hotw-setting hotw-camera-options" bng-nav-priority-container>
        <div class="hotw-setting-copy">
          <strong><HotwIcon name="camera" />{{t("First-person cameras")}}</strong>
          <span>{{t("Add the active vehicle camera to hide the driver's head in that view.")}}</span>
        </div>
        <div class="hotw-camera-controls">
          <BngButton v-if="firstPersonCameras.canRemove" :accent="ACCENTS.secondary" :disabled="cameraBusy" @click="changeFirstPersonCamera('remove',firstPersonCameras.current)">{{t("Remove current camera")}}</BngButton>
          <BngButton v-else :accent="ACCENTS.secondary" :disabled="cameraBusy || !firstPersonCameras.canAdd" @click="changeFirstPersonCamera('add',firstPersonCameras.current)">{{t("Add current camera")}}</BngButton>
          <BngButton :accent="ACCENTS.outlined" :aria-expanded="cameraListOpen" aria-controls="hotw-first-person-camera-list" @click="cameraListOpen=!cameraListOpen">
            {{t("Added cameras")}} <HotwIcon name="chevron-right" class="hotw-camera-chevron" />
          </BngButton>
          <ul v-show="cameraListOpen" id="hotw-first-person-camera-list" :aria-label="t('Added cameras')">
            <li v-for="name in firstPersonCameras.modes" :key="name" class="hotw-camera-option">
              <span>{{name}}</span>
              <BngButton :accent="ACCENTS.outlined" :aria-label="t('Remove {name}',{name})" :title="t('Remove {name}',{name})" :disabled="cameraBusy" @click="changeFirstPersonCamera('remove',name)"><HotwIcon name="trash" /></BngButton>
            </li>
            <li v-if="!firstPersonCameras.modes.length" class="hotw-camera-empty">{{t("No cameras added.")}}</li>
          </ul>
        </div>
      </div>
      </section>
      <section class="hotw-animation-group" :aria-label="t(&quot;Driving animation&quot;)">
      <h4 class="hotw-group-title"><HotwIcon name="wheel" />{{t("Driving")}}</h4>
      <fieldset class="hotw-options">
      <SettingRow icon="hand" :title="t(&quot;One-handed driving&quot;)" :description="t(&quot;Keep one hand on the wheel and rest the other on the gear lever, when available.&quot;)" switch-row><BngSwitch v-model="interfaceSettings.animation.relaxed" :disabled="editing || locked" :aria-label="t(&quot;One-handed driving&quot;)" @update:model-value="interfaceChanged" /></SettingRow>
        <SettingRow icon="wheel" :title="t(&quot;Steering animation&quot;)" :description="t(&quot;Move the hands with the steering wheel.&quot;)" switch-row><BngSwitch v-model="interfaceSettings.animation.steering" :aria-label="t(&quot;Enable steering animation&quot;)" @update:model-value="interfaceChanged" /></SettingRow>
        <SettingRow icon="pedal" :title="t(&quot;Pedal animation&quot;)" :description="t(&quot;Move the feet with the pedals.&quot;)" switch-row><BngSwitch v-model="interfaceSettings.animation.pedals" :aria-label="t(&quot;Enable pedal animation&quot;)" @update:model-value="interfaceChanged" /></SettingRow>
        <SettingRow icon="wheel" :title="t(&quot;Horn animation&quot;)" :description="t(&quot;Reach for the horn while honking.&quot;)" switch-row><BngSwitch v-model="interfaceSettings.animation.horn" :aria-label="t(&quot;Enable horn animation&quot;)" @update:model-value="interfaceChanged" /></SettingRow>
        <SettingRow icon="shifter" :title="t(&quot;Gear shift animation&quot;)" :description="t(&quot;Animate shifts with the lever and paddles.&quot;)" switch-row><BngSwitch v-model="interfaceSettings.animation.shifting" :aria-label="t(&quot;Enable gear shift animation&quot;)" @update:model-value="interfaceChanged" /></SettingRow>
        <SettingRow icon="handbrake" :title="t('Handbrake animation')" :description="t('Animate handbrake use.')" switch-row><BngSwitch v-model="interfaceSettings.animation.handbrake" :aria-label="t('Enable handbrake animation')" @update:model-value="interfaceChanged" /></SettingRow>
      </fieldset>
      </section>

      </template>
      <template v-if="splitContent" #tail><SupportProject :busy="supportBusy" @copy="copySupport" /></template>
    </CharacterPanel>

    <div v-if="tab==='debug'" class="hotw-body">
      <h3 class="hotw-section-title" data-hotw-section="general" tabindex="-1" data-hotw-icon="general"><HotwIcon name="general" /><span>{{t("General")}}</span></h3>
      <fieldset class="hotw-options">
        <SettingRow icon="body" :title="t(&quot;Enable mod&quot;)" :description="t(&quot;Show HOTW characters. Turning this off restores the game&#x27;s occupants. The current vehicle may reload.&quot;)" switch-row><BngSwitch :model-value="interfaceSettings.general.enabled" :aria-label="t(&quot;Enable mod&quot;)" @update:model-value="value=>generalChanged('enabled',value)" /></SettingRow>
        <SettingRow icon="settings" :title="t(&quot;Language&quot;)" :description="t(&quot;Use the game&#x27;s language or choose your own.&quot;)"><HotwSelect v-model="interfaceSettings.general.language" :options="languageOptions" :config="selectConfig" :disabled="locked" :aria-label="t(&quot;Language&quot;)" @update:model-value="interfaceChanged" /></SettingRow>
        <SettingRow icon="posture" :title="t(&quot;Limit limb stretching&quot;)" :description="t(&quot;Keep arms and legs within their natural reach.&quot;)" switch-row><BngSwitch :model-value="interfaceSettings.general.limitLimbStretch" :aria-label="t(&quot;Limit limb stretching&quot;)" @update:model-value="value=>generalChanged('limitLimbStretch',value)" /></SettingRow>
      </fieldset>

      <h3 class="hotw-section-title" data-hotw-section="configurations" tabindex="-1" data-hotw-icon="configurations"><HotwIcon name="configurations" /><span>{{t("Configurations")}}</span></h3>
      <div class="hotw-configurations" :aria-label="t(&quot;Configuration status&quot;)">
        <div v-if="state.available" class="hotw-saved-wheel hotw-config-card" role="status"><strong><HotwIcon name="body" />{{t("Body")}}<span class="hotw-config-badge" :class="{'is-configured':state.hasSavedBodyConfiguration || state.hasDefaultBodyConfiguration}">{{t(state.hasSavedBodyConfiguration?'Saved':state.hasDefaultBodyConfiguration?'Included':'Not configured')}}</span></strong><p>{{t(state.hasSavedBodyConfiguration?'This vehicle has a saved body configuration.':state.hasDefaultBodyConfiguration?'This vehicle uses a body configuration included with the mod.':'This vehicle uses the default body position.')}}</p></div>
        <div v-if="state.available" class="hotw-saved-wheel hotw-config-card" role="status"><strong><HotwIcon name="wheel" />{{t("Steering wheel")}}<span class="hotw-config-badge" :class="{'is-configured':state.hasSavedConfiguration || state.hasDefaultConfiguration}">{{t(state.hasSavedConfiguration?'Saved':state.hasDefaultConfiguration?'Included':'Not configured')}}</span></strong><p>{{t(state.hasSavedConfiguration ? 'This steering wheel has a saved configuration.' : state.hasDefaultConfiguration ? 'This steering wheel uses a configuration included with the mod.' : 'This steering wheel has no configuration.')}}</p></div>
        <div v-if="pedalStatus" class="hotw-saved-wheel hotw-saved-pedal hotw-config-card" role="status"><strong><HotwIcon name="pedal" />{{t("Pedals")}}<span class="hotw-config-badge" :class="{'is-configured':pedalStatus.hasSavedConfiguration || pedalStatus.hasDefaultConfiguration}">{{t(pedalStatus.hasSavedConfiguration?'Saved':pedalStatus.hasDefaultConfiguration?'Included':'Not configured')}}</span></strong><p>{{t(pedalStatus.hasSavedConfiguration?'These pedals have a saved configuration.':pedalStatus.hasDefaultConfiguration?'These pedals use a configuration included with the mod.':'These pedals have no saved configuration.')}}</p></div>
        <div v-for="control in leverConfigurations" :key="control.label" class="hotw-saved-wheel hotw-config-card hotw-lever-status" role="status">
          <strong><HotwIcon :name="control.icon" />{{t(control.label)}}<span class="hotw-config-badge" :class="{'is-configured':control.configured}">{{t(control.badge)}}</span></strong>
          <p>{{t(control.message)}}</p>
        </div>
      </div>

      <h3 class="hotw-section-title" data-hotw-section="overlay" tabindex="-1" data-hotw-icon="layers"><HotwIcon name="layers" /><span>{{t("Debug overlay")}}</span></h3>
      <fieldset class="hotw-options">
        <SettingRow icon="debug" :title="t(&quot;Enable debug&quot;)" :description="t(&quot;Show technical helpers around the driver.&quot;)" switch-row><BngSwitch v-model="interfaceSettings.debug.enabled" :aria-label="t(&quot;Enable debug overlay&quot;)" @update:model-value="interfaceChanged" /></SettingRow>
        <SettingRow icon="skeleton" :title="t(&quot;IK skeleton&quot;)" :disabled="!interfaceSettings.debug.enabled" :description="t(&quot;Show the complete driver skeleton, including finger bones.&quot;)" switch-row><BngSwitch v-model="interfaceSettings.debug.skeleton" :disabled="!interfaceSettings.debug.enabled" :aria-label="t(&quot;Show IK skeleton&quot;)" @update:model-value="interfaceChanged" /></SettingRow>
        <SettingRow icon="target" :title="t(&quot;Hand targets&quot;)" :disabled="!interfaceSettings.debug.enabled" :description="t(&quot;Show contact points and wrist-to-target lines.&quot;)" switch-row><BngSwitch v-model="interfaceSettings.debug.targets" :disabled="!interfaceSettings.debug.enabled" :aria-label="t(&quot;Show hand targets&quot;)" @update:model-value="interfaceChanged" /></SettingRow>
        <SettingRow icon="code" :title="t(&quot;Technical values&quot;)" :disabled="!interfaceSettings.debug.enabled" :description="t(&quot;Show local coordinates beside each IK point.&quot;)" switch-row><BngSwitch v-model="interfaceSettings.debug.values" :disabled="!interfaceSettings.debug.enabled" :aria-label="t(&quot;Show technical values&quot;)" @update:model-value="interfaceChanged" /></SettingRow>
        <SettingRow icon="wheel" :title="t(&quot;Wheel reference&quot;)" :disabled="!interfaceSettings.debug.enabled" :description="t(&quot;Show wheel center, hand contacts and normal axis.&quot;)" switch-row><BngSwitch v-model="interfaceSettings.debug.wheel" :disabled="!interfaceSettings.debug.enabled" :aria-label="t(&quot;Show wheel reference&quot;)" @update:model-value="interfaceChanged" /></SettingRow>
      </fieldset>


    </div>

    <SupportProject v-if="!splitContent" :busy="supportBusy" @copy="copySupport" />

    </div>
    </div>
    <aside ref="editorFooter" v-show="editing" class="hotw-editor-footer" :aria-label="t(&quot;Editing actions&quot;)">
      <div ref="editorActions">
        <TargetPicker v-if="handEditing" :key="menuPlayer" :kind="handTarget" :side="handTarget==='wheel' ? side : undefined"
          :editor="activeHandEditor" :disabled="locked || contactBusy || !interfaceSettings.general.enabled"
          @busy="targetBusy=$event" @opened="activeHandEditor===0 && beginTargetOnly(handTarget)" @error="error" />
        <div v-if="handEditing || (tab==='arms' && session)" class="hotw-actions">
          <BngButton class="hotw-reset" :accent="ACCENTS.outlined" @click="resetEditing" :disabled="locked || contactBusy || !canResetEditing"><HotwIcon name="reset" /> {{resetEditingLabel}}</BngButton>
          <footer class="hotw-footer">
            <BngButton :accent="ACCENTS.secondary" @click="finishEditing(false)" :disabled="locked || contactBusy"><HotwIcon name="close" /> {{t("Cancel")}}</BngButton>
            <BngButton :accent="ACCENTS.main" @click="finishEditing(true)" :disabled="locked || contactBusy || bendPending || widthPending || extensionPending"><HotwIcon name="check" /> {{t("Save")}}</BngButton>
          </footer>
        </div>
      </div>
    </aside>
  </section>
</template>

<script setup>
import {t,setHotwLanguage,useHotwLanguage} from './i18n.js'
const language=useHotwLanguage()
const languageOptions=computed(()=>[{value:'auto',label:t('Automatic')},...language.value.languages])
import {ref,computed,watch,onMounted,onBeforeUnmount,defineComponent,h,nextTick,provide} from 'vue'
import {vBngScopedNav,vBngOnUiNav,vBngUiNavScroll} from '@/common/directives'
import {useUINavState} from '@/services/uiNavState'
import {useScopedNav} from '@/services/scopedNav/api'
import {useBridge} from '@/bridge'
import {openConfirmation,confirmCancelButtons} from '@/services/popup'
import HotwIcon from './HotwIcon.vue'
import HotwSlider from './HotwSlider.vue'
import HotwAxes from './HotwAxes.vue'
import HotwStickSurface from './HotwStickSurface.vue'
import HotwSelect from './HotwSelect.vue'
import {BngButton,BngSwitch,BngBinding,BngIcon,icons,ACCENTS} from '@/common/components/base'
import FeetCalibration from './FeetCalibration.vue'
import LeverCalibration from './LeverCalibration.vue'
import TargetPicker from './TargetPicker.vue'
import CharacterPanel from './CharacterPanel.vue'
import PassengerToggle from './PassengerToggle.vue'
import ScaleControl from './ScaleControl.vue'
import SupportProject from './SupportProject.vue'

const props=defineProps({closeMenu:Function})
const passengerLinks=ref({visibility:{head:true,upperBody:true,lowerBody:true,hands:true,arms:true},animation:{eyes:true,headPhysics:true,headStraight:true,headMovement:true,headTilt:true}}),passengerLinkBusy=ref(false),passengerLinkPending=ref(null)
function acceptPassengerLinks(data){if(data.links&&!passengerLinkBusy.value)passengerLinks.value=data.links}
async function changePassengerLink(path,value){
  if(passengerLinkBusy.value)return
  const [group,key]=path.split('.'),previous=passengerLinks.value[group][key]
  passengerLinks.value[group][key]=value;passengerLinkBusy.value=true;passengerLinkPending.value=path
  try{const data=check(await lua('setPassengerOptionLink',group,key,value));if(!disposed)passengerLinks.value=data.links}
  catch(e){if(!disposed)passengerLinks.value[group][key]=previous;error(e)}
  finally{passengerLinkBusy.value=false;passengerLinkPending.value=null}
}
const SettingRow=defineComponent({props:{icon:String,title:String,description:String,boldDescription:Boolean,switchRow:Boolean,disabled:Boolean,passenger:String},setup(props,{slots}){return()=>{
  const description=t(props.description)
  const target=props.passenger?.split('.')
  return h('div',{class:['hotw-setting',props.switchRow&&'hotw-setting-switch',props.disabled&&'hotw-disabled',target&&'hotw-setting-passenger'],'aria-disabled':props.disabled||undefined,'bng-nav-priority-container':''},[
    h('div',{class:'hotw-setting-copy'},[h('strong',{},[h(HotwIcon,{name:props.icon}),t(props.title)]),h('span',{},props.boldDescription?h('b',description):description)]),
    target?h('div',{class:'hotw-option-controls'},[slots.default?.(),h(PassengerToggle,{modelValue:passengerLinks.value[target[0]][target[1]],label:t('Apply {option} to passengers',{option:t(props.title)}),disabled:props.disabled||!interfaceSettings.value[target[0]][target[1]],busy:passengerLinkPending.value===props.passenger,'onUpdate:modelValue':value=>changePassengerLink(props.passenger,value)})]):slots.default?.()
  ])
}}})
const {api,events}=useBridge()
const firstPersonCameras=ref({modes:[]}),cameraBusy=ref(false),cameraListOpen=ref(false)
let cameraRevision=0
async function refreshFirstPersonCameras(){
  if(tab.value!=='character' || cameraBusy.value)return
  const player=menuPlayer.value
  const revision=++cameraRevision
  try{
    const result=await request(player,'getFirstPersonCameras')
    if(!disposed && revision===cameraRevision && menuPlayer.value===player && result?.success){
      result.modes=Array.isArray(result.modes)?result.modes:[]
      if(JSON.stringify(result)!==JSON.stringify(firstPersonCameras.value))firstPersonCameras.value=result
    }
  }catch{}
}
async function changeFirstPersonCamera(action,name){
  if(cameraBusy.value)return
  const player=menuPlayer.value
  ++cameraRevision
  cameraBusy.value=true
  try{
    const result=check(await request(player,'changeFirstPersonCamera',action,name))
    result.modes=Array.isArray(result.modes)?result.modes:[]
    if(!disposed && menuPlayer.value===player)firstPersonCameras.value=result
  }catch(e){error(e)}
  finally{cameraBusy.value=false;if(!disposed)refreshFirstPersonCameras()}
}
const supportBusy=ref(false)
async function copySupport(){if(supportBusy.value)return;supportBusy.value=true;try{check(await lua('copySupportLink'))}catch(e){error(e)}finally{if(!disposed)supportBusy.value=false}}
const selectConfig={label:option=>option.label,value:option=>option.value}
const handTarget=ref('wheel'),switchingHandTarget=ref(false),finishingHands=ref(false)
const leverBusy=ref(false),leverEditor=ref(null),leverStatus=ref(null)
const handbrakeBusy=ref(false),handbrakeEditor=ref(null),handbrakeStatus=ref(null)
const hornBusy=ref(false),hornEditor=ref(null),hornStatus=ref(null)
const contactEditors={
  lever:{editor:leverEditor,busy:leverBusy,status:leverStatus,reset:'Reset gear lever'},
  handbrake:{editor:handbrakeEditor,busy:handbrakeBusy,status:handbrakeStatus,reset:'Reset handbrake'},
  horn:{editor:hornEditor,busy:hornBusy,status:hornStatus,reset:'Reset horn'},
}
const contactBusy=computed(()=>Object.values(contactEditors).some(item=>item.busy.value))
const leverConfigurations=computed(()=>[
  {label:'Gear lever',icon:'shifter',status:leverStatus.value,missing:'No gear lever found in this vehicle.'},
  {label:'Handbrake',icon:'handbrake',status:handbrakeStatus.value,missing:'No handbrake lever found in this vehicle.'},
].map(({label,icon,status,missing})=>{
  const saved=status?.available && status.hasSavedConfiguration
  const included=status?.available && status.hasDefaultConfiguration
  return {label,icon,configured:saved||included,
    badge:saved?'Saved':included?'Included':status?.available?'Not configured':'Not found',
    message:saved?'Saved configuration for this item.':included?'Configuration included with the mod.':status?.available?'No saved configuration.':missing}
}))
const handTargetOptions=[{label:'Steering wheel',value:'wheel'},{label:'Gear lever',value:'lever'},{label:'Handbrake',value:'handbrake'},{label:'Horn',value:'horn'}]
const PlacementRow=defineComponent({setup(){return()=>h(SettingRow,{class:'hotw-placement-target',icon:handTarget.value==='lever'?'shifter':handTarget.value,title:'Editing target',description:'Choose the steering wheel, gear lever, handbrake or horn.'},{default:()=>h(HotwSelect,{modelValue:handTarget.value,options:handTargetOptions,config:selectConfig,disabled:locked.value||contactBusy.value,'aria-label':t('Hand placement target'),'onUpdate:modelValue':changeHandTarget})})}})
const tabs=[{label:'Body',value:'arms',icon:'body'},{label:'Hands',value:'hands',icon:'hand'},{label:'Feet',value:'feet',icon:'feet'},{label:'Character',value:'character',icon:'character'},{label:'Settings',value:'debug',icon:'settings'}]
const characterBusy=ref(false),footEditing=ref(false),targetBusy=ref(false),targetOnly=ref({}),editorActions=ref(null),confirming=ref(false)
let confirmation=null
async function confirmReset(target){
  if(disposed||confirming.value)return false
  confirming.value=true
  try{
    confirmation=openConfirmation(t('Reset {target}?',{target:t(target)}),t('Reset {target} to the default settings? Your current adjustments will be replaced.',{target:t(target)}),confirmCancelButtons({confirmLabel:t('Reset'),cancelLabel:t('Cancel'),destructive:true,outsideCancel:false}),'',false)
    return (await confirmation)===true
  }catch(e){if(!disposed)error(e);return false}
  finally{confirmation=null;confirming.value=false}
}
onBeforeUnmount(()=>confirmation?.close(false))
function warnEditing(){notify('Save or cancel your changes before leaving editing mode.','warning')}
function guardOutside(event){if(event.target?.closest?.('.toast-item'))return;if(!confirming.value&&editing.value&&tabInputVisible()&&!panel.value.contains(event.target)){event.preventDefault();event.stopImmediatePropagation();warnEditing()}}
const feetBusy=ref(false)
const pedalStatus=ref(null)
async function refreshPedalStatus(){const player=menuPlayer.value;try{const data=check(await lua('getPedalSettings'));if(!disposed&&player===menuPlayer.value)pedalStatus.value=data.available?data:null}catch(e){error(e)}}
const handOptions=[{label:'Left hand',value:'L'},{label:'Right hand',value:'R'}],modeOptions=[{label:'Move',value:'position'},{label:'Rotate',value:'rotation'}]
const empty=()=>({L:{position:[0,0,0],rotation:[0,0,0],closure:0},R:{position:[0,0,0],rotation:[0,0,0],closure:0},arms:{position:[0,0,0],rotation:[0,0,0],natural:true,bend:.08,elbowWidth:0,legExtension:0}})
const defaultInterface=()=>({general:{enabled:true,limitLimbStretch:false,language:'auto'},visibility:{hands:true,arms:true,body:true,upperBody:true,lowerBody:true,head:true},animation:{eyes:true,headPhysics:true,headMovement:false,headView:true,cameraAtHead:true,headStraight:true,headTilt:0,steering:true,pedals:true,shifting:true,handbrake:true,horn:true,relaxed:false},debug:{enabled:false,values:true,targets:true,skeleton:true,wheel:false}}),copy=value=>JSON.parse(JSON.stringify(value))
function handClosureInput(value){if(!session.value||locked.value)return;draft.value[side.value].closure=Math.max(-1,Math.min(1,Number(value)/100));schedule()}
function normalize(value){const result=empty();for(const hand of ['L','R'])for(const field of ['position','rotation'])if(value?.[hand]?.[field])result[hand][field]=[...value[hand][field]];for(const hand of ['L','R'])result[hand].closure=Number(value?.[hand]?.closure??0);if(value?.arms){for(const field of ['position','rotation'])if(value.arms[field])result.arms[field]=[...value.arms[field]];result.arms.natural=value.arms.natural!==false;result.arms.bend=Number(value.arms.bend??.08);result.arms.elbowWidth=Number(value.arms.elbowWidth??0);result.arms.legExtension=Number(value.arms.legExtension??0)}return result}

const state=ref({available:false}),draft=ref(empty()),session=ref(null),message=ref(''),interfaceSettings=ref(defaultInterface())
const tab=ref('arms'),side=ref('L'),mode=ref('position'),fine=ref(false),armMode=ref('position'),armFine=ref(false),wheelGrid=ref(null),bodyGrid=ref(null),panel=ref(null),content=ref(null),tabList=ref(null)
const expanded=ref(false),panelWidth=ref(0),panelHeight=ref(0),editorFooter=ref(null),footerHeight=ref(0)
const twoColumns=computed(()=>expanded.value && panelWidth.value>=680 && panelHeight.value>=550)
const splitContent=computed(()=>twoColumns.value && tab.value!=='debug' && (tab.value!=='arms' || state.value.available))
let panelObserver
onMounted(()=>{
  panelObserver=new ResizeObserver(entries=>{
    for(const entry of entries){
      if(entry.target===editorFooter.value){
        footerHeight.value=entry.borderBoxSize[0].blockSize
      }else{
        panelWidth.value=entry.contentRect.width
        panelHeight.value=entry.contentRect.height
      }
    }
  })
  panelObserver.observe(panel.value)
  panelObserver.observe(editorFooter.value,{box:'border-box'})
})
onBeforeUnmount(()=>panelObserver?.disconnect())
const selectedContact=computed(()=>tab.value==='hands'?contactEditors[handTarget.value]:undefined)
const activeHandEditor=computed(()=>handTarget.value==='wheel' ? session.value ?? 0 : selectedContact.value?.editor.value?.session ?? 0)
const handEditing=computed(()=>tab.value==='hands'&&(Boolean(session.value)||Object.keys(targetOnly.value).length>0||Object.values(contactEditors).some(item=>item.editor.value?.session)))
const editing=computed(()=>Boolean(session.value)||handEditing.value||footEditing.value)
const canResetEditing=computed(()=>selectedContact.value?Boolean(selectedContact.value.editor.value?.session):Boolean(session.value&&state.value.available))
const resetEditingLabel=computed(()=>selectedContact.value?t(selectedContact.value.reset):`${t('Reset')} ${t(tab.value==='arms'?'body':'hands')}`)
watch([editing,confirming],updateTabInput)

const {isControllerUsed:controller}=useUINavState(panel)
provide('hotwController',controller)
const menuPlayers=ref([]),menuPlayer=ref(0),playerLoading=ref(false)
function playerColor(player){return /^#[0-9a-f]{6}$/i.test(player.color||'')?player.color:'var(--accent)'}
provide('hotwMenuPlayer',menuPlayer)
provide('hotwMenuRequest',()=>{
  const player=menuPlayer.value
  return (name,...args)=>request(player,name,...args)
})
const triggerHeld={subtab_l:false,subtab_r:false}
const scopedNav=useScopedNav()
function captureTabs(event){
  const name=event.detail?.name
  if(!['tab_l','tab_r','subtab_l','subtab_r'].includes(name)||!tabInputVisible())return
  event.preventDefault();event.stopPropagation()
  if(name.startsWith('subtab_')){controllerTab(event);return}
  if(editing.value){if(event.detail.value)warnEditing();return}
  // Native controls trap these events inside their own scopes. Forward the
  // main-category event outside this panel so the pause menu retains LB/RB.
  const parent=panel.value?.parentElement
  if(parent)parent.dispatchEvent(new CustomEvent(event.type,{bubbles:true,cancelable:true,detail:{...event.detail,targetScope:scopedNav.getScopeForElement(parent)?.scopeId}}))
}
function controllerTab(event){
  const {name,value}=event.detail,amount=Number(value)||0
  if(amount<.15)triggerHeld[name]=false
  if(!tabInputVisible())return true
  if(amount>=.5&&!triggerHeld[name]){
    triggerHeld[name]=true
    const direction=name==='subtab_l'?-1:1
    if(!confirming.value){
      if(editing.value)moveTab(direction)
      else scopedNav.activateScope('hotw-settings').then(()=>{if(!disposed&&!confirming.value&&tabInputVisible())moveTab(direction)})
    }
  }
  return false
}
function controllerBack(){if(editing.value){warnEditing();editorActions.value?.querySelector('button')?.focus();return false}return true}
const grid=computed(()=>tab.value==='arms'?bodyGrid.value:wheelGrid.value)
const activeSection=ref('general')
let sectionJump=null
function cancelSectionJump(){sectionJump=null}
const sections=ref([])
let sectionObserver=null,sectionRequest=null
function collectSections(){const next=sectionElements().map(element=>({id:element.dataset.hotwSection,label:(element.querySelector(':scope > span:not(.hotw-icon)')||element).textContent.trim(),icon:element.dataset.hotwIcon||'move'}));if(JSON.stringify(next)!==JSON.stringify(sections.value))sections.value=next;if(!next.some(section=>section.id===activeSection.value))activeSection.value=next[0]?.id||''}
function queueSections(){if(sectionRequest===null)sectionRequest=requestAnimationFrame(()=>{sectionRequest=null;collectSections()})}

function sectionElements(){return [...(content.value?.querySelectorAll('h3[data-hotw-section]')||[])].filter(element=>element.getClientRects().length>0)}
function scrollArea(){
  if(!splitContent.value)return content.value
  return [...(content.value?.querySelectorAll('.hotw-editor-options')||[])].find(element=>element.getClientRects().length)
}
function updateSection(event){
  const area=scrollArea()
  if(!area || (event && event.target!==area))return
  if(sectionJump){activeSection.value=sectionJump;return}
  const elements=sectionElements().filter(element=>area.contains(element))
  if(!elements.length)return
  const top=area.getBoundingClientRect().top+16
  let current=elements[0]
  for(const element of elements)if(element.getBoundingClientRect().top<=top)current=element
  if(area.scrollHeight-area.scrollTop-area.clientHeight<2&&area.scrollTop>0)current=elements[elements.length-1]
  activeSection.value=current.dataset.hotwSection
}
function goToSection(id){
  const element=sectionElements().find(e=>e.dataset.hotwSection===id)
  if(!element)return
  const area=splitContent.value ? element.closest('.hotw-editor-options,.hotw-character-list') : content.value
  sectionJump=id
  if(area)area.scrollTo({top:area.scrollTop+element.getBoundingClientRect().top-area.getBoundingClientRect().top-8,behavior:window.matchMedia('(prefers-reduced-motion: reduce)').matches?'auto':'smooth'})
  element.focus({preventScroll:true})
  activeSection.value=id
}
const bendDraft=ref(.08),bendPending=ref(false),widthDraft=ref(0),widthPending=ref(false),extensionDraft=ref(0),extensionPending=ref(false)
const sizeBusy=ref(false)
const actionBusy=ref(false),updating=ref(false),dragging=ref(false),locked=computed(()=>playerLoading.value||confirming.value||actionBusy.value||dragging.value||switchingHandTarget.value||finishingHands.value||sizeBusy.value||targetBusy.value)
// Only an active panel's operation may hold navigation. Hidden editors can
// finish background reads without trapping the player on the Body tab.
const navigationBusy=computed(()=>locked.value || (tab.value==='feet'&&feetBusy.value) || (tab.value==='character'&&characterBusy.value) || Boolean(selectedContact.value?.busy.value))
function tabDisabled(){return navigationBusy.value}
function selectTab(value,focus=false){if(disposed||tabDisabled(value)||!tabs.some(item=>item.value===value))return;if(value!==tab.value&&editing.value){warnEditing();return}tab.value=value;if(focus)nextTick(()=>tabList.value?.querySelector('[data-hotw-tab="'+value+'"]')?.focus())}
function moveTab(direction){const options=tabs.filter(item=>!tabDisabled(item.value));if(!options.length)return;const index=options.findIndex(item=>item.value===tab.value);selectTab(options[(index+direction+options.length)%options.length].value,true)}
let tabInputTimer=null,lastTabInput=null
function textEntry(target){return Boolean(target?.closest?.('textarea,select,[contenteditable]:not([contenteditable="false"]),input:not([type="range"]):not([type="checkbox"]):not([type="radio"]):not([type="button"]):not([type="submit"])'))}
function tabInputVisible(){const host=panel.value;return !disposed&&Boolean(host?.getClientRects().length)&&window.getComputedStyle(host).visibility!=='hidden'&&!document.querySelector('.hotw-hub-dialog[open]')}
function shortcutTab(direction,source){
  if(!tabInputVisible()||textEntry(document.activeElement))return
  const now=performance.now()
  // Some CEF builds also send DOM keydown. One physical press must move once.
  if(lastTabInput&&lastTabInput.source!==source&&lastTabInput.direction===direction&&now-lastTabInput.at<150)return
  lastTabInput={direction,source,at:now};moveTab(direction)
}
function nativeTabInput(direction){if(direction===-1||direction===1)shortcutTab(direction,'native')}
function updateTabInput(){const visible=tabInputVisible();lua('setTabInput',visible&&!confirming.value&&!textEntry(document.activeElement),visible&&editing.value).catch(error)}
function tabShortcut(e){
  if(disposed||confirming.value||e.defaultPrevented||e.isComposing||e.repeat||e.ctrlKey||e.altKey||e.metaKey)return
  const key=e.key?.toLowerCase(),host=panel.value
  if(!['q','e'].includes(key)||!host?.getClientRects().length||window.getComputedStyle(host).visibility==='hidden')return
  // The pause menu can keep focus outside the mod. Capture at the window,
  // but leave text entry and other editable fields alone.
  const target=e.target||document.activeElement
  if(textEntry(target))return
  e.preventDefault();e.stopPropagation();shortcutTab(key==='e'?1:-1,'dom')
}
function tabKeys(e){if(e.defaultPrevented||e.isComposing||e.ctrlKey||e.altKey||e.metaKey||!['ArrowLeft','ArrowRight','Home','End'].includes(e.key))return;e.preventDefault();e.stopPropagation();if(e.key==='ArrowLeft'||e.key==='ArrowRight')moveTab(e.key==='ArrowRight'?1:-1);else{const options=tabs.filter(item=>!tabDisabled(item.value));if(options.length)selectTab(options[e.key==='Home'?0:options.length-1].value,true)}}
const activeScope=computed(()=>tab.value==='arms'?'arms':'hands'),activeMode=computed(()=>activeScope.value==='arms'?armMode.value:mode.value),activeFine=computed(()=>activeScope.value==='arms'?armFine.value:fine.value)
// Rotation tilts around the axes perpendicular to each screen direction.
const activeAxes=computed(()=>activeMode.value==='rotation'?[2,0,1]:[0,2,1]),activeDirections=computed(()=>activeMode.value==='rotation'?[-1,-1,-1]:[-1,1,-1])
const activeExtent=computed(()=>activeMode.value==='position'?(activeScope.value==='arms' ? .5 : .25):180),activeStep=computed(()=>(activeMode.value==='position' ? .005 : 2)*(activeFine.value ? .2 : 1))
const activeVector=computed(()=>activeScope.value==='arms'?draft.value.arms[activeMode.value]:draft.value[side.value][activeMode.value])
const dotStyle=computed(()=>({left:(50+activeVector.value[activeAxes.value[0]]/activeExtent.value*46*activeDirections.value[0])+'%',top:(50-activeVector.value[activeAxes.value[1]]/activeExtent.value*46*activeDirections.value[1])+'%'}))
const format=n=>(n>=0?'+':'')+(n*(activeMode.value==='position'?100:1)).toFixed(activeMode.value==='position'?1:0)+(activeMode.value==='position'?' cm':'\u00b0'),vectorText=(values,degrees=false)=>values.map(value=>(value>=0?'+':'')+Number(value).toFixed(degrees?1:3)+(degrees?'\u00b0':'')).join(' / ')

let disposed=false,frameRequest=null,pollTimer=null,pending=null,inflight=null,revision=0,gesture=null,interfaceTimer=null,errorSerial=0
function request(player,name,...args){
  const routed=player!==0
  const payload=JSON.stringify(routed?[player,name,...args]:args)
  let eq='='
  while(payload.includes(']'+eq+']'))eq+='='
  const operation=routed?'menuCommand':name
  return new Promise((resolve,reject)=>{
    try{api.engineLua('(function() local a=jsonDecode(['+eq+'['+payload+']'+eq+']); return extensions.hotw.'+operation+'(unpack(a)) end)()',resolve)}
    catch(e){reject(e)}
  })
}
function lua(name,...args){return request(menuPlayer.value,name,...args)}
let playerListRevision=0
async function refreshMenuPlayers(){
  const revision=++playerListRevision
  try{
    const result=await request(0,'getMenuPlayers')
    if(disposed||revision!==playerListRevision)return
    menuPlayers.value=Array.isArray(result)?result:[]
    if(!menuPlayers.value.some(player=>player.player===menuPlayer.value))
      await chooseMenuPlayer(menuPlayers.value[0]?.player??0,true)
  }catch(e){error(e)}
}
async function chooseMenuPlayer(player,removed=false){
  if(disposed||menuPlayer.value===player||(!removed&&(editing.value||navigationBusy.value)))return
  playerLoading.value=true
  const old=menuPlayer.value
  try{
    if(interfaceTimer!==null)saveInterface()
    await interfaceWrite
    if(disposed||menuPlayer.value!==old)return
    const id=session.value
    if(id)request(old,'closeHandEditor',id,false).catch(()=>{})
    discardTargetOnly(old)
    session.value=null;footEditing.value=false
    bendPending.value=false;widthPending.value=false;extensionPending.value=false
    state.value={available:false}
    draft.value=empty()
    pedalStatus.value=null;leverStatus.value=null;handbrakeStatus.value=null;hornStatus.value=null
    menuPlayer.value=player
    await Promise.all([refresh(),loadInterface(),tab.value==='debug'?refreshPedalStatus():null])
  }finally{if(!disposed)playerLoading.value=false}
}
function check(data){if(!data||data.success===false)throw Error(data?.message||'Please try again.');return data}function accept(data){check(data);if(disposed)return;state.value=data;if(data.values){draft.value=normalize(data.values);if(!bendPending.value)bendDraft.value=draft.value.arms.bend;if(!widthPending.value)widthDraft.value=draft.value.arms.elbowWidth;if(!extensionPending.value)extensionDraft.value=draft.value.arms.legExtension;}message.value=data.message||''}function notify(text,type='info',persistent=false){if(disposed)return;events.emit('toastrMsg',{label:'hotw-editor-status',type,title:'Hands on the Wheel: '+t({success:'Success',warning:'Warning',info:'Status',error:'Error'}[type]||'Status'),msg:t(text),config:{timeOut:persistent?0:type==='error'?10000:3000,closeButton:true}})}function error(e){if(!disposed){errorSerial++;message.value=e.message||String(e);notify(message.value,'error')}}
async function paintBusy(text='Loading, please wait...'){actionBusy.value=true;notify(text,'info',true);await nextTick();await new Promise(resolve=>requestAnimationFrame(()=>requestAnimationFrame(resolve)))}
async function open(){if(disposed||actionBusy.value)return;actionBusy.value=true;try{if(disposed)return;const data=check(await lua('openHandEditor',activeScope.value));if(disposed){if(data.session)await lua('closeHandEditor',data.session,false);return}if(!data.session)throw Error(data.message||'Could not start editing.');bendPending.value=false;widthPending.value=false;extensionPending.value=false;accept(data);session.value=data.session;notify('Editing mode is ready.');if(session.value&&activeScope.value==='hands'&&(side.value!=='L'||mode.value!=='position'))schedule('hands')}catch(e){error(e)}finally{if(!disposed)actionBusy.value=false}}
function beginTargetOnly(kind){if(interfaceSettings.value.general.enabled)targetOnly.value[kind]=true}
function discardTargetOnly(player){
  for(const kind of Object.keys(targetOnly.value))request(player,'finishTargetOnly',kind,false).catch(()=>{})
  targetOnly.value={}
}
function setEditing(enabled){
  if(enabled){
    if(tab.value==='hands'&&!state.value.available)beginTargetOnly('wheel')
    else open()
  }else if(editing.value)warnEditing()
}
async function changeHandTarget(value){
  if(value===handTarget.value||locked.value||contactBusy.value)return
  const keepEditing=handEditing.value
  const area=scrollArea(),heading=sectionElements().find(e=>e.dataset.hotwSection==='setup')
  const offset=area&&heading?heading.getBoundingClientRect().top-area.getBoundingClientRect().top:null,top=area?.scrollTop||0
  switchingHandTarget.value=true
  try{
    await flush()
    for(const [target,item] of Object.entries(contactEditors))if(item.editor.value?.session)await item.editor.value.setActive(target===value)
    handTarget.value=value;await nextTick()
    await new Promise(resolve=>requestAnimationFrame(()=>requestAnimationFrame(resolve)))
    const selected=contactEditors[value]
    if(keepEditing){
      if(selected){if(selected.status.value?.available&&!selected.editor.value?.session)await selected.editor.value.open()}
      else if(!session.value&&state.value.available)await open()
    }
  }catch(e){error(e)}finally{
    await nextTick()
    const next=sectionElements().find(e=>e.dataset.hotwSection==='setup')
    const restore=()=>{
      const currentArea=scrollArea()
      if(!currentArea)return
      currentArea.scrollTo({top:next&&offset!==null?currentArea.scrollTop+next.getBoundingClientRect().top-currentArea.getBoundingClientRect().top-offset:top,behavior:'auto'})
      updateSection()
    }
    restore();await new Promise(resolve=>requestAnimationFrame(resolve));restore()
    switchingHandTarget.value=false
  }
}
async function refresh(){const player=menuPlayer.value;try{const data=await lua('getWheelSettings');if(player===menuPlayer.value)accept(data)}catch(e){if(player===menuPlayer.value)error(e)}}
async function loadInterface(){const player=menuPlayer.value;try{const data=check(await lua('getInterfaceSettings'));if(!disposed&&player===menuPlayer.value){setHotwLanguage(data.localization);interfaceSettings.value={general:{...defaultInterface().general,...data.general},visibility:{...defaultInterface().visibility,...data.visibility},animation:{...defaultInterface().animation,...data.animation},debug:{...defaultInterface().debug,...data.debug}}}}catch(e){error(e)}}
async function gameLanguageChanged(){if(disposed||interfaceSettings.value.general.language!=='auto')return;try{const data=check(await lua('getInterfaceSettings'));if(!disposed&&interfaceSettings.value.general.language==='auto')setHotwLanguage(data.localization)}catch(e){error(e)}}
let interfaceWrite=Promise.resolve()
function generalChanged(key,value){if(editing.value){warnEditing();return}interfaceSettings.value.general[key]=value;interfaceChanged()}
function saveInterface(){
  clearTimeout(interfaceTimer);interfaceTimer=null
  const player=menuPlayer.value,value=copy(interfaceSettings.value)
  interfaceWrite=interfaceWrite.then(async()=>{
    const result=check(await request(player,'applyInterfaceSettings',value))
    if(!disposed&&player===menuPlayer.value&&result.general?.language===interfaceSettings.value.general.language)setHotwLanguage(result.localization)
  }).catch(error)
}
function interfaceChanged(){clearTimeout(interfaceTimer);interfaceTimer=setTimeout(saveInterface,0)}
async function applyPosture(field,value){
  if(disposed||locked.value)return
  try{actionBusy.value=true;await flush();if(disposed)return
    const owner=state.value.key+'|'+state.value.vehicleKey+'|'+state.value.vehicleId
    const data=check(await lua('applyBodyPosture',owner,field,value));
    if(field==='elbowWidth')widthPending.value=false;if(field==='legExtension')extensionPending.value=false;if(field==='bend')bendPending.value=false
    accept(data);notify('Posture applied.',session.value?'info':'success')
  }catch(e){error(e);if(!session.value)await refresh()}finally{if(!disposed)actionBusy.value=false}
}
function armOptionChanged(){Promise.resolve().then(()=>{if(!draft.value.arms.natural){bendPending.value=false;bendDraft.value=draft.value.arms.bend}applyPosture('natural',draft.value.arms.natural)})}
async function editOptionsChanged(scope){if(disposed||locked.value||!session.value)return;const serial=errorSerial;try{actionBusy.value=true;if(disposed)return;schedule(scope);await flush();if(serial===errorSerial)notify('Preview is ready.')}catch(e){error(e)}finally{if(!disposed)actionBusy.value=false}}
function bendInput(e){if(disposed || locked.value || !draft.value.arms.natural)return;bendDraft.value=clamp(Number(e.target.value),.25);bendPending.value=Math.abs(bendDraft.value-draft.value.arms.bend)>.000001;}
function widthInput(e){if(disposed || locked.value)return;widthDraft.value=clamp(Number(e.target.value),.25);widthPending.value=Math.abs(widthDraft.value-draft.value.arms.elbowWidth)>.000001;}
function extensionInput(e){if(disposed||locked.value)return;extensionDraft.value=Math.max(0,Math.min(1,Number(e.target.value)));extensionPending.value=Math.abs(extensionDraft.value-draft.value.arms.legExtension)>.000001;}
async function applyExtension(){if(extensionPending.value)await applyPosture('legExtension',extensionDraft.value)}
async function applyWidth(){if(widthPending.value)await applyPosture('elbowWidth',widthDraft.value)}
async function applyBend(){if(bendPending.value&&draft.value.arms.natural)await applyPosture('bend',bendDraft.value)}
function queuePump(){if(frameRequest!==null||disposed)return;frameRequest=requestAnimationFrame(()=>{frameRequest=null;pump()})}function schedule(scope=activeScope.value){if(disposed||!session.value)return;pending={scope,id:session.value,values:copy(draft.value),side:side.value,mode:mode.value,revision:++revision};state.value={...state.value,origin:'Unsaved changes',dirty:true};message.value='';queuePump()}
function pump(){if(disposed||inflight||!pending)return;const item=pending;pending=null;updating.value=true;const run=(async()=>{if(disposed)return;const data=check(await(item.scope==='arms'?lua('previewArmEditor',item.id,item.values):lua('previewHandEditor',item.id,item.values,item.side,item.mode)));if(!disposed&&session.value===item.id&&revision===item.revision)accept(data)})();const tracked=run.catch(error).finally(()=>{if(inflight===tracked)inflight=null;if(!disposed){updating.value=false;if(pending)queuePump()}});inflight=tracked}
async function flush(){if(frameRequest!==null){cancelAnimationFrame(frameRequest);frameRequest=null}pump();while(inflight){await inflight;if(pending)pump()}if(pending)return flush()}function flushSoon(){flush().catch(error)}const clamp=(n,max)=>Math.max(-max,Math.min(max,n))
function startGrid(e){if(disposed||actionBusy.value||sizeBusy.value||!session.value||e.button!==0)return;e.preventDefault();grid.value.focus();grid.value.setPointerCapture(e.pointerId);const rect=grid.value.getBoundingClientRect();gesture={id:e.pointerId,rect,base:[...activeVector.value],x:e.clientX,y:e.clientY,axes:[...activeAxes.value],directions:[...activeDirections.value],scope:activeScope.value,side:side.value,mode:activeMode.value,extent:activeExtent.value,fine:activeFine.value};dragging.value=true;moveGrid(e)}function gestureVector(g){return g.scope==='arms'?draft.value.arms[g.mode]:draft.value[g.side][g.mode]}
function moveGrid(e){const g=gesture;if(!g||g.id!==e.pointerId)return;const values=gestureVector(g),sx=g.rect.width*.46,sy=g.rect.height*.46;values[g.axes[0]]=clamp(g.fine?g.base[g.axes[0]]+(e.clientX-g.x)/sx*g.extent*.2*g.directions[0]:(e.clientX-g.rect.left-g.rect.width/2)/sx*g.extent*g.directions[0],g.extent);values[g.axes[1]]=clamp(g.fine?g.base[g.axes[1]]-(e.clientY-g.y)/sy*g.extent*.2*g.directions[1]:-(e.clientY-g.rect.top-g.rect.height/2)/sy*g.extent*g.directions[1],g.extent);schedule(g.scope)}function endGrid(e){if(!gesture||(e&&e.pointerId!==gesture.id))return;gesture=null;dragging.value=false;flushSoon()}
function stickMove(x,y){if(disposed||actionBusy.value||sizeBusy.value||!session.value)return;const amount=activeExtent.value*(activeFine.value?.2:1);for(const [axis,delta]of [[0,x],[1,y]])activeVector.value[activeAxes.value[axis]]=clamp(activeVector.value[activeAxes.value[axis]]+delta*amount*activeDirections.value[axis],activeExtent.value);schedule()}
function axisInput(axis,value){if(disposed||actionBusy.value||sizeBusy.value||!session.value)return;activeVector.value[activeAxes.value[axis]]=clamp(value*activeDirections.value[axis],activeExtent.value);schedule()}
function keyDown(e){const keys={ArrowLeft:[0,-1],ArrowRight:[0,1],ArrowUp:[1,1],ArrowDown:[1,-1]};if(!keys[e.key]||actionBusy.value||sizeBusy.value||!session.value)return;e.preventDefault();e.stopPropagation();const[component,direction]=keys[e.key];activeVector.value[activeAxes.value[component]]=clamp(activeVector.value[activeAxes.value[component]]+direction*activeStep.value*activeDirections.value[component],activeExtent.value);schedule()}
async function close(saveChanges){if(actionBusy.value||!session.value||(saveChanges&&(bendPending.value||widthPending.value||extensionPending.value)))return;const id=session.value;try{await paintBusy(saveChanges?'Saving, please wait...':'Closing, please wait...');if(saveChanges)await flush();else{pending=null;if(frameRequest!==null){cancelAnimationFrame(frameRequest);frameRequest=null}if(inflight)await inflight.catch(()=>{})}if(disposed)return;const data=check(await lua('closeHandEditor',id,saveChanges));bendPending.value=false;widthPending.value=false;extensionPending.value=false;accept(data);session.value=null;notify(saveChanges?'Configuration saved.':'Changes discarded.',saveChanges?'success':'info')}catch(e){error(e)}finally{if(!disposed)actionBusy.value=false}}
async function finishEditing(save){
  if(locked.value||contactBusy.value)return
  if(tab.value!=='hands'){await close(save);return}
  if(save&&(bendPending.value||widthPending.value||extensionPending.value))return
  finishingHands.value=true
  try {
    if(session.value){
      await close(save)
      if(session.value)return
    }
    for(const item of Object.values(contactEditors)){
      const editor=item.editor.value
      if(editor?.session&&!await editor.close(save,true))return
    }
    const targetKinds=Object.keys(targetOnly.value)
    for(const kind of targetKinds){
      check(await lua('finishTargetOnly',kind,save))
      delete targetOnly.value[kind]
    }
    if(save&&targetKinds.length){await refresh();notify('Vehicle target saved.','success')}
  }catch(e){error(e)}finally{finishingHands.value=false}
}
async function resetEditing(){
  if(locked.value||contactBusy.value||!canResetEditing.value)return
  if(selectedContact.value)await selectedContact.value.editor.value.reset()
  else await reset()
}
async function reset(){if(locked.value||!session.value)return;const id=session.value,scope=tab.value;if(!await confirmReset(scope==='arms'?'body':'hands')||disposed||session.value!==id||tab.value!==scope)return;actionBusy.value=true;pending=null;if(frameRequest!==null){cancelAnimationFrame(frameRequest);frameRequest=null}try{await paintBusy('Resetting, please wait...');if(inflight)await inflight;if(disposed)return;const data=check(await lua(tab.value==='arms'?'resetArmEditor':'resetHandEditor',session.value));bendPending.value=false;widthPending.value=false;extensionPending.value=false;accept(data);notify('Default settings restored. Save to keep this change.')}catch(e){error(e)}finally{if(!disposed)actionBusy.value=false}}
watch([side,mode],()=>{if(session.value&&!disposed)editOptionsChanged('hands')})
watch(tab,async value=>{cancelSectionJump();if(value==='debug')refreshPedalStatus();await nextTick();collectSections();scrollArea()?.scrollTo({top:0,behavior:'auto'});activeSection.value=sections.value[0]?.id||''})
watch(handTarget,async()=>{cancelSectionJump();await nextTick();collectSections();updateSection()})
watch([tab,menuPlayer],([ ,player],[ ,previous])=>{
  if(player!==previous)firstPersonCameras.value={modes:[]}
  refreshFirstPersonCameras()
})
onMounted(()=>events.on('onCameraNameChanged',refreshFirstPersonCameras))
onBeforeUnmount(()=>events.off('onCameraNameChanged',refreshFirstPersonCameras))
watch(()=>state.value.vehicleId,(id,previous)=>{if(previous!=null&&id!==previous&&!finishingHands.value)discardTargetOnly(menuPlayer.value)})
onMounted(()=>{collectSections();sectionObserver=new MutationObserver(queueSections);sectionObserver.observe(content.value,{subtree:true,childList:true,characterData:true,attributes:true,attributeFilter:['style','data-hotw-icon']})})
onBeforeUnmount(()=>{sectionObserver?.disconnect();if(sectionRequest!==null)cancelAnimationFrame(sectionRequest)})
onMounted(()=>{window.addEventListener('keydown',tabShortcut,true);window.addEventListener('click',guardOutside,true);window.addEventListener('focusin',updateTabInput);events.on('SettingsChanged',gameLanguageChanged);events.on('HotwSplitScreenChanged',refreshMenuPlayers);refreshMenuPlayers();events.on('HotwTabInput',nativeTabInput);events.on('HotwEditorExitBlocked',warnEditing);updateTabInput();tabInputTimer=setInterval(()=>{updateTabInput();refreshFirstPersonCameras()},1000)})
onBeforeUnmount(()=>{window.removeEventListener('keydown',tabShortcut,true);window.removeEventListener('click',guardOutside,true);window.removeEventListener('focusin',updateTabInput);events.off('SettingsChanged',gameLanguageChanged);events.off('HotwSplitScreenChanged',refreshMenuPlayers);events.off('HotwTabInput',nativeTabInput);events.off('HotwEditorExitBlocked',warnEditing);clearInterval(tabInputTimer);lua('setTabInput',false).catch(()=>{})})
onMounted(()=>{loadInterface();refresh();pollTimer=setInterval(async()=>{if(disposed||actionBusy.value||playerLoading.value||updating.value||pending||gesture)return;const player=menuPlayer.value;try{if(tab.value==='debug')await refreshPedalStatus();const data=check(await request(player,'getWheelSettings'));if(disposed||player!==menuPlayer.value)return;if(data.key!==state.value.key||data.vehicleKey!==state.value.vehicleKey||data.vehicleId!==state.value.vehicleId||data.available!==state.value.available){const id=session.value;session.value=null;bendPending.value=false;widthPending.value=false;extensionPending.value=false;accept(data);if(id)await lua('closeHandEditor',id,false)}else{state.value={...state.value,hasSavedConfiguration:Boolean(data.hasSavedConfiguration),hasDefaultConfiguration:Boolean(data.hasDefaultConfiguration),hasSavedBodyConfiguration:Boolean(data.hasSavedBodyConfiguration),hasDefaultBodyConfiguration:Boolean(data.hasDefaultBodyConfiguration)}}}catch(e){error(e)}},1000)})
onBeforeUnmount(()=>{events.emit('toastrClose','hotw-editor-status');disposed=true;if(frameRequest!==null)cancelAnimationFrame(frameRequest);clearInterval(pollTimer);clearTimeout(interfaceTimer);pending=null;gesture=null;const id=session.value,player=menuPlayer.value;discardTargetOnly(player);if(id)Promise.resolve(inflight).catch(()=>{}).then(()=>request(player,'closeHandEditor',id,false)).catch(()=>{})})
</script>

<style>
.hotw-player-content { display: contents; }
.hotw-menu-players { display: flex; flex-wrap: wrap; gap: 6px; padding: 0 0 12px; }
.hotw-menu-players button { appearance: none; display: inline-flex; flex: 1 0 auto; align-items: center; justify-content: center; gap: 7px; min-height: 34px; padding: 5px 9px; border: 1px solid var(--border); border-bottom: 2px solid var(--player-color); border-radius: 5px; background: var(--field); color: var(--muted); font: inherit; cursor: pointer; }
.hotw-menu-players button[aria-pressed="true"] { border-color: var(--player-color); background: color-mix(in srgb,var(--field),var(--player-color) 20%); color: #fff; }
.hotw-menu-players button:hover:not(:disabled),.hotw-menu-players button.focus-visible { color: #fff; }
.hotw-menu-players button:disabled { opacity: .65; cursor: default; }
.hotw-menu-players .hotw-icon,.hotw-menu-players .icon-base { width: 16px; height: 16px; --bng-icon-size: 16px; }
.hotw-section-links { display: grid; grid-auto-flow: column; grid-auto-columns: minmax(0,1fr); gap: 6px; width: 100%; padding: 0 0 16px; }
.hotw-section-links button { appearance: none; border: 1px solid var(--border); border-radius: 5px; display: grid; place-items: center; min-width: 0; min-height: 38px; padding: 8px; background: var(--field); color: var(--muted); font: 500 11px/1.3 var(--fnt-defs, 'Noto Sans'); cursor: pointer; }
.hotw-section-links .hotw-icon { width: 20px; height: 20px; }
.hotw-panel:not(.hotw-controller) .hotw-section-links button:hover,.hotw-section-links button.focus-visible { color: #fff; border-color: var(--muted); }
.hotw-section-links button.active { color: #fff; border-color: var(--accent); background: rgba(255,102,0,.1); }


.hotw-panel {
  --accent: var(--bng-orange-400, #f60);
  --muted: var(--bng-cool-gray-300, #adb3bb);
  --card: rgba(32, 36, 44, .96);
  --field: #151920;
  --border: rgba(174, 180, 188, .14);
  box-sizing: border-box;
  position: relative;
  width: 100%;
  padding: 0;
  display: flex;
  flex-direction: column;
  height: calc(100vh - 6rem);
  max-height: 100%;
  min-height: 0;
  min-width: 0;
  max-width: 480px;
  container-type: inline-size;
  color: var(--bng-off-white, #f2f2f2);
  font: 14px/1.45 var(--fnt-defs, 'Noto Sans');
  overflow: hidden;
}
.hotw-panel * { box-sizing: border-box; }
.hotw-camera-options { display: grid; grid-template-columns: minmax(0, 1fr) minmax(0, 48%); gap: 14px; align-items: start; margin-bottom: 18px; }
.hotw-camera-controls { display: grid; gap: 6px; min-width: 0; }
.hotw-camera-controls > .bng-button { --bng-button-margin: 0; min-width: 0; min-height: 34px; font-size: 13px; line-height: 1.3; font-weight: 600; white-space: normal; }
.hotw-camera-controls ul { list-style: none; margin: 0; padding: 0 5px; border: 1px solid var(--border); border-radius: 5px; background: var(--field); }
.hotw-camera-option { display: flex; align-items: center; justify-content: space-between; gap: 6px; padding: 5px 0; overflow-wrap: anywhere; }
.hotw-camera-option + .hotw-camera-option { border-top: 1px solid var(--border); }
.hotw-camera-option span { min-width: 0; }
.hotw-camera-option .bng-button { flex: none; min-width: 30px; padding: 4px; }
.hotw-camera-empty { padding: 8px 3px; color: var(--muted); }
.hotw-camera-controls [aria-expanded="true"] .hotw-camera-chevron { transform: rotate(90deg); }
.pause-layout .menu-content .menu-content-main > .menu-content-card-1:has(.hotw-panel.hotw-expanded) { width: min(920px,100%); }
.hotw-panel.hotw-expanded { max-width: 920px; }
@media (max-width: 520px) {
  .hotw-header .hotw-expand { display: none; }
}
.hotw-panel.focus-visible::before,.hotw-panel .focus-visible:not(.bng-select):not(.bng-switch):not(.bng-slider-container):not(.bng-button)::before,.hotw-panel .bng-button[bng-no-nav].focus-visible::before { display: none !important; }
.hotw-panel.focus-visible,.hotw-panel:focus-visible,.hotw-panel .focus-visible,.hotw-panel :focus-visible { outline: none; }
.hotw-navigation { flex: none; padding: 18px 18px 0; }
.hotw-scroll { overflow-anchor: none; flex: 1; min-height: 0; overflow: hidden auto; overscroll-behavior: contain; padding: 0 18px 18px; scrollbar-width: thin; scrollbar-color: var(--accent) var(--field); }
[data-hotw-section]:focus { outline: none; }
.hotw-header { display: flex; flex-wrap: wrap; align-items: baseline; gap: 6px 10px; padding: 2px 0 20px; }
.hotw-header h2 { margin: 0; font-size: 23px; line-height: 1.25; font-weight: 700; letter-spacing: -.4px; }
.hotw-header-actions { display: flex; align-self: center; gap: 6px; margin-inline-start: auto; }
.hotw-header-action { display: grid; place-items: center; flex: none; width: 32px; height: 30px; border: 1px solid var(--border); border-radius: 6px; background: var(--field); color: var(--muted); cursor: pointer; }
.hotw-header-action .hotw-icon { width: 18px; height: 18px; }
.hotw-header-action:hover,.hotw-header-action:focus-visible,.hotw-header-action.focus-visible { border-color: var(--accent); color: #fff; }
.hotw-header-action:disabled { opacity: .45; cursor: default; }
.hotw-version { color: var(--muted); font-size: 11px; line-height: 1.4; font-weight: 500; white-space: nowrap; }
.hotw-tab-navigation { display: flex; align-items: stretch; gap: 2px; margin-bottom: 12px; border-bottom: 1px solid var(--border); }
.hotw-tab-hint { flex: 0 0 24px; display: grid; place-items: center; pointer-events: none; user-select: none; }
.hotw-tab-hint.is-disabled { opacity: .45; }
.hotw-tab-hint .hotw-icon { width: 20px; height: 20px; }
.hotw-tabs { display: flex; flex: 1; min-width: 0; gap: 2px; padding: 0; }
.hotw-tabs button {
  appearance: none; border: 0; border-radius: 6px 6px 0 0;
  background: transparent; color: var(--muted); min-width: 0; flex: 1 1 auto;
  padding: 12px 5px; display: flex; align-items: center; justify-content: center;
  gap: 5px; font: 600 14px var(--fnt-defs, 'Noto Sans'); cursor: pointer;
}
.hotw-tabs button span { min-width: 0; overflow-wrap: anywhere; }
.hotw-panel:not(.hotw-controller) .hotw-tabs button:hover,.hotw-tabs button.focus-visible { background: rgba(255,255,255,.05); color: #f2f2f2; }
.hotw-tabs button.active { background: var(--card); color: #fff; box-shadow: inset 0 -3px 0 var(--accent); }

.hotw-tabs .hotw-icon { width: 19px; height: 19px; }
.hotw-body { padding: 0; }
.hotw-section-title { display: flex; align-items: center; gap: 9px; margin: 24px 0 12px; padding-bottom: 10px; border-bottom: 1px solid var(--border); font-size: 18px; line-height: 1.3; font-weight: 700; }
.hotw-section-title .hotw-icon { width: 20px; height: 20px; --bng-icon-size: 20px; font-size: 20px; flex: 0 0 20px; color: inherit; --bng-icon-color: currentColor; }
.hotw-group-title { display: flex; align-items: center; gap: 8px; margin: 16px 0 10px; font-size: 13px; font-weight: 600; color: var(--muted); }
.hotw-group-title .hotw-icon { width: 18px; height: 18px; }
.hotw-body > .hotw-section-title:first-child,.hotw-editor-primary > .hotw-section-title:first-child { margin-top: 0; }
.hotw-scroll.hotw-split-content { overflow: clip; padding-bottom: 0; }
.hotw-split-content .hotw-player-content { height: 100%; }
.hotw-split-content .hotw-editor-layout { display: grid; height: 100%; grid-template: minmax(0,1fr) / repeat(2,minmax(0,1fr)); gap: 18px; }
.hotw-split-content .hotw-editor-options,
.hotw-split-content .hotw-character-list { min-height: 0; overflow: hidden auto; overscroll-behavior: contain; scrollbar-width: thin; scrollbar-color: var(--accent) var(--field); padding: 0 6px 18px 0; }
.hotw-split-content .hotw-editor-options > .hotw-section-title:first-child,
.hotw-split-content .hotw-passengers > .hotw-section-title:first-child { margin-top: 0; }
.hotw-split-content .hotw-editor-primary:not(.hotw-character-list),
.hotw-split-content .hotw-placement-card { display: flex; flex-direction: column; min-height: 0; }
.hotw-split-content .hotw-editor-options { margin-bottom: var(--hotw-footer-space,0px); }
.hotw-split-content .hotw-placement-card { flex: 1 1 auto; margin-bottom: 10px; }
.hotw-split-content .hotw-editor {
  --hotw-grid-size: min(calc(100cqw - 70px),max(75px,calc(100cqh - 38px)));
  display: flex; justify-content: center; flex: 1 1 auto; min-height: 0; container-type: size;
}
.hotw-split-content .hotw-grid-wrap { flex: 0 0 var(--hotw-grid-size); }
.hotw-split-content .hotw-axes { flex: 0 0 56px; align-self: flex-start; height: calc(var(--hotw-grid-size) + 38px); }
.hotw-options { display: flex; flex-direction: column; gap: 8px; border: 0; padding: 0; margin: 0 0 18px; min-width: 0; }
.hotw-setting { background: var(--card); border: 1px solid var(--border); border-radius: 7px; padding: 14px; }
.hotw-options .hotw-setting { display: grid; grid-template-columns: repeat(auto-fit,minmax(min(100%,160px),1fr)); gap: 16px; align-items: center; }
.hotw-options .hotw-setting-switch { grid-template-columns: minmax(0,1fr) 44px; }
.hotw-options .hotw-setting-passenger { grid-template-columns: minmax(0,1fr) auto; }
.hotw-option-controls { display: flex; align-items: center; justify-content: flex-end; gap: 14px; min-width: 0; }
.hotw-range-target .hotw-range { flex: 1; min-width: 0; }
.hotw-options .hotw-placement-target { grid-template-columns: minmax(0,1fr); gap: 10px; }
.hotw-setting-copy { min-width: 0; }
.hotw-setting-copy strong { display: flex; align-items: center; gap: 8px; font-size: 14px; line-height: 1.3; font-weight: 650; overflow-wrap: anywhere; }
.hotw-setting-copy strong .hotw-icon { width: 18px; height: 18px; color: var(--muted); flex: none; }
.hotw-setting-copy span { display: block; margin-top: 6px; color: var(--muted); font-size: 12px; line-height: 1.5; }
.hotw-setting-copy span b { font-weight: 700; }
.hotw-setting .bng-select { width: 100%; --font-size: .85rem; }
.hotw-setting-switch .bng-switch { --bng-switch-toggle-size: 18px; justify-self: end; margin-right: 2px; }
.hotw-placement-card { padding: 16px; box-shadow: 0 2px 8px rgba(0,0,0,.1); }
.hotw-edit-toggle { margin: 0 0 16px; padding: 0 0 16px; border-bottom: 1px solid var(--border); }
.hotw-edit-toggle .hotw-setting { display: grid; grid-template-columns: minmax(0,1fr) 44px; gap: 16px; align-items: center; border: 0; border-radius: 0; padding: 0; background: transparent; }
.hotw-edit-toggle .hotw-setting-copy strong { font-size: 15px; }
.hotw-editor { display: grid; grid-template-columns: minmax(0,1fr) 56px; gap: 14px; align-items: stretch; margin-top: 16px; }
.hotw-grid {
  position: relative; aspect-ratio: 1; overflow: hidden; cursor: crosshair;
  touch-action: none; border: 1px solid var(--border); border-radius: 5px;
  background-color: var(--field);
  background-image: linear-gradient(rgba(174,180,188,.065) 1px,transparent 1px), linear-gradient(90deg,rgba(174,180,188,.065) 1px,transparent 1px), linear-gradient(rgba(174,180,188,.18) 1px,transparent 1px), linear-gradient(90deg,rgba(174,180,188,.18) 1px,transparent 1px);
  background-size: 10% 10%, 10% 10%, 50% 50%, 50% 50%;
}
.hotw-grid:hover,.hotw-grid.focus-visible,.hotw-grid.hotw-stick-active { border-color: var(--accent); }
.hotw-point { position: absolute; transform: translate(-50%,-50%); width: 17px; height: 17px; border-radius: 50%; background: #f2f2f2; border: 3px solid var(--accent); box-shadow: 0 0 0 3px rgba(255,102,0,.12); pointer-events: none; }
.hotw-readout { display: flex; justify-content: space-between; gap: 10px; margin-top: 10px; color: var(--muted); font-size: 10px; }
.hotw-readout > span { min-width: 0; flex: 1 1 auto; }
.hotw-readout > span:last-child { text-align: right; }
.hotw-readout b { display: block; margin-top: 2px; color: #f2f2f2; font: 12px var(--fnt-mono, monospace); font-variant-numeric: tabular-nums; }
.hotw-bend-controls { display: flex; flex-direction: column; gap: 10px; min-width: 0; }
.hotw-bend-notice { font-size: 11px; color: var(--muted); line-height: 1.45; }
.hotw-range { display: grid; grid-template-columns: minmax(0,1fr) 42px; gap: 10px; align-items: center; }
.hotw-range input { width: 100%; min-width: 0; margin: 0; accent-color: var(--accent); }
.hotw-range output { font: 12px var(--fnt-mono, monospace); text-align: right; font-variant-numeric: tabular-nums; }
.hotw-saved-wheel { margin: 0 0 18px; padding: 12px 14px; border: 1px solid var(--border); border-left: 3px solid var(--accent); border-radius: 4px 7px 7px 4px; background: var(--card); color: #f2f2f2; font-size: 12px; line-height: 1.55; }
.hotw-configurations { display: grid; gap: 8px; margin-bottom: 20px; }
.hotw-config-card { margin: 0; border-left: 1px solid var(--border); border-radius: 7px; }
.hotw-config-card strong { display: flex; flex-wrap: wrap; align-items: center; gap: 8px; font-size: 13px; }
.hotw-config-card strong .hotw-icon { width: 17px; height: 17px; color: var(--muted); }
.hotw-config-card p { margin: 8px 0 0; color: var(--muted); font-size: 12px; }
.hotw-config-badge { margin-left: auto; padding: 2px 7px; border: 1px solid var(--border); border-radius: 4px; color: var(--muted); font-size: 10px; font-weight: 500; white-space: nowrap; }
.hotw-config-badge.is-configured { color: var(--accent); background: rgba(255,102,0,.07); }
.hotw-actions { margin: 18px 0 0; padding-top: 14px; border-top: 1px solid var(--border); }
.hotw-panel .bng-button { align-items: center; column-gap: .4em; }
.hotw-panel .bng-button > .hotw-icon { display: block; align-self: center; width: 1em; height: 1em; }
.hotw-panel .hotw-actions .bng-button { --bng-button-max-width: none; --bng-button-margin: 0px; }
.hotw-reset { width: 100%; }
.hotw-footer { display: flex; flex-wrap: wrap; gap: 10px; padding-top: 10px; }
.hotw-panel .hotw-footer > .bng-button { flex: 1; min-width: 0; }
.hotw-editor-footer { flex: none; max-height: 45%; overflow: auto; padding: 12px 18px; background: #1b2028; border-top: 1px solid var(--border); box-shadow: 0 -4px 12px #0003; }
.hotw-split-content + .hotw-editor-footer { position: absolute; inset-inline-end: 18px; bottom: 10px; width: calc((100% - 54px) / 2); padding: 12px; border: 1px solid var(--border); border-radius: 7px; box-shadow: none; }
.hotw-editor-footer .hotw-actions { margin: 0; padding: 0; border: 0; }
.hotw-panel .bng-button { min-width: 0; max-width: 100%; white-space: normal; }
.hotw-grid-wrap { min-width: 0; }
.hotw-panel .bng-select { min-width: 0; max-width: 100%; }
@container (max-width: 400px) {
  .hotw-navigation { padding: 12px 10px 0; }
  .hotw-scroll { padding: 0 10px 12px; }
  .hotw-header { padding-bottom: 12px; }
  .hotw-header h2 { font-size: 20px; }
  .hotw-tabs button { font-size: 13px; padding: 10px 3px; }
  .hotw-tab-hint { flex-basis: 18px; }
  .hotw-tab-hint .hotw-icon { width: 16px; height: 16px; }
  .hotw-editor { grid-template-columns: minmax(0,1fr) 48px; gap: 10px; }
  .hotw-placement-card,.hotw-setting { padding: 12px; }
  .hotw-editor-footer { padding: 10px; }
}
@media (max-height: 650px) {
  .hotw-panel { height: calc(100vh - 4rem); }
  .hotw-navigation { padding-top: 10px; }
  .hotw-header { padding-bottom: 10px; }
}
.hotw-support { margin: 24px 0 0; padding: 16px; border: 1px solid var(--border); border-radius: 8px; background: var(--card); }
.hotw-support-row { display: flex; align-items: center; gap: 14px; }
.hotw-coffee-logo { display: block; width: 52px; height: 52px; flex: none; border-radius: 10px; box-shadow: 0 2px 8px rgba(0,0,0,.2); }
.hotw-support-details { display: flex; flex-direction: column; align-items: flex-start; gap: 6px; min-width: 0; }
.hotw-support-details strong { font-size: 16px; font-weight: 700; }
.hotw-support p { margin: 0; color: var(--muted); font-size: 12px; line-height: 1.55; }
.hotw-support-link { display: flex; flex-wrap: wrap; align-items: center; gap: 12px; margin-top: 16px; padding: 10px 12px; border: 1px solid var(--border); border-radius: 5px; background: var(--field); }
.hotw-support-url { flex: 1; min-width: 150px; font-size: 12px; overflow-wrap: anywhere; user-select: text; color: #f2f2f2; }
.hotw-panel .hotw-copy-link { --bng-button-margin: 0px; font-size: 12px; flex: none; }
.hotw-empty { padding: 10px 0; margin: 0; color: var(--muted); font-size: 12px; line-height: 1.5; }
.hotw-disabled { opacity: .5; pointer-events: none; }
@media (max-width: 360px) {
  .hotw-navigation { padding: 14px 14px 0; }
  .hotw-scroll { padding: 0 14px 14px; }
  .hotw-options .hotw-setting:not(.hotw-setting-switch) { grid-template-columns: 1fr; }
  .hotw-editor { grid-template-columns: minmax(0,1fr) 48px; gap: 10px; }
  .hotw-placement-card { padding: 12px; }
  .hotw-tabs button { flex-direction: column; font-size: 13px; padding: 10px 3px; gap: 4px; }
  .hotw-support-row { gap: 10px; }
  .hotw-support { padding: 12px; }
  .hotw-support-link { padding: 10px; gap: 10px; }
}
.hotw-tab-hint .binding-wrapper{font-size:18px}
.hotw-range .hotw-native-slider{width:100%;min-width:0}
</style>
