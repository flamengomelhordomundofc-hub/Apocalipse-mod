import os, json, zlib, struct, math, wave, subprocess

def write_file(path, content):
    os.makedirs(os.path.dirname(path) or ".", exist_ok=True)
    with open(path, "w", encoding="utf-8", newline="\n") as f:
        f.write(content.lstrip("\n"))

def write_json(path, obj):
    os.makedirs(os.path.dirname(path) or ".", exist_ok=True)
    with open(path, "w", encoding="utf-8", newline="\n") as f:
        json.dump(obj, f, indent=2, ensure_ascii=False)

# ==============================================================================
# 1. CLASSES JAVA DO CLIENTE (HUD, MENU GUI, MODELOS 3D, RENDERERS, CEU/NEBLINA)
# ==============================================================================

write_file("src/main/java/com/apocalipse/client/ClientApocalypseState.java", """
package com.apocalipse.client;

import com.apocalipse.network.ModNetwork;

public class ClientApocalypseState {
    public static boolean active = false;
    public static int stage = 0;
    public static String currentEvent = "NONE";
    public static int eventTicks = 0;
    public static int bossesDefeated = 0;

    public static float energy = 100.0F;
    public static float maxEnergy = 100.0F;
    public static int level = 1;
    public static int xp = 0;
    public static int skillPoints = 2;
    public static int unlockedPowersMask = (1 << 0) | (1 << 1) | (1 << 8) | (1 << 9);
    public static int celestialRep = 0;
    public static int demonicRep = 0;
    public static int corruption = 0;
    public static int selectedPower = 0;
    public static int transformation = 0;
    public static int cooldown = 0;
    public static int mobsSlain = 0;
    public static int questsCompleted = 0;
    public static boolean questActive = false;
    public static int questProgress = 0;
    public static int questGoal = 5;

    public static boolean isPowerUnlocked(int id) {
        return id >= 0 && id < 30 && (unlockedPowersMask & (1 << id)) != 0;
    }

    public static void updateWorld(boolean a, int s, String ev, int ticks, int bosses) {
        active = a; stage = s; currentEvent = ev; eventTicks = ticks; bossesDefeated = bosses;
    }

    public static void updatePlayer(ModNetwork.SyncPlayerPacket p) {
        energy = p.energy; maxEnergy = p.maxEnergy; level = p.level; xp = p.xp;
        skillPoints = p.skillPoints; unlockedPowersMask = p.unlockedPowersMask;
        celestialRep = p.celestialRep; demonicRep = p.demonicRep; corruption = p.corruption;
        selectedPower = p.selectedPower; transformation = p.transformation; cooldown = p.cooldown;
        mobsSlain = p.mobsSlain; questsCompleted = p.questsCompleted;
        questActive = p.questActive; questProgress = p.questProgress; questGoal = p.questGoal;
    }
}
""")

write_file("src/main/java/com/apocalipse/client/ClientHooks.java", """
package com.apocalipse.client;

import net.minecraft.client.Minecraft;

public class ClientHooks {
    public static void openMenu() {
        Minecraft.getInstance().setScreen(new ApocalypseScreen());
    }
}
""")

write_file("src/main/java/com/apocalipse/client/ApocalypseEntityModel.java", """
package com.apocalipse.client;

import com.apocalipse.ApocalipseMod;
import com.mojang.blaze3d.vertex.PoseStack;
import com.mojang.blaze3d.vertex.VertexConsumer;
import net.minecraft.client.model.EntityModel;
import net.minecraft.client.model.geom.ModelLayerLocation;
import net.minecraft.client.model.geom.ModelPart;
import net.minecraft.client.model.geom.PartPose;
import net.minecraft.client.model.geom.builders.*;
import net.minecraft.resources.ResourceLocation;
import net.minecraft.util.Mth;
import net.minecraft.world.entity.Mob;

public class ApocalypseEntityModel<T extends Mob> extends EntityModel<T> {
    public static final ModelLayerLocation LAYER =
            new ModelLayerLocation(new ResourceLocation(ApocalipseMod.MOD_ID, "apocalypse_entity"), "main");

    private final ModelPart head, body, rightArm, leftArm, rightLeg, leftLeg, steed;
    private final ModelPart horns, halo, crown;
    private final ModelPart leftWing, rightWing, leftWing2, rightWing2, leftWing3, rightWing3;
    private final ModelPart steedFL, steedFR, steedBL, steedBR;

    private final boolean hasHorns, hasHalo, hasCrown, hasWings, hasSixWings, hasMount;

    public ApocalypseEntityModel(ModelPart root, boolean horns, boolean halo, boolean crown, boolean wings, boolean sixWings, boolean mount) {
        this.head = root.getChild("head");
        this.horns = head.getChild("horns");
        this.halo = head.getChild("halo");
        this.crown = head.getChild("crown");

        this.body = root.getChild("body");
        this.leftWing = body.getChild("left_wing");
        this.rightWing = body.getChild("right_wing");
        this.leftWing2 = body.getChild("left_wing_2");
        this.rightWing2 = body.getChild("right_wing_2");
        this.leftWing3 = body.getChild("left_wing_3");
        this.rightWing3 = body.getChild("right_wing_3");

        this.rightArm = root.getChild("right_arm");
        this.leftArm = root.getChild("left_arm");
        this.rightLeg = root.getChild("right_leg");
        this.leftLeg = root.getChild("left_leg");

        this.steed = root.getChild("steed");
        this.steedFL = steed.getChild("steed_fl");
        this.steedFR = steed.getChild("steed_fr");
        this.steedBL = steed.getChild("steed_bl");
        this.steedBR = steed.getChild("steed_br");

        this.hasHorns = horns; this.hasHalo = halo; this.hasCrown = crown;
        this.hasWings = wings; this.hasSixWings = sixWings; this.hasMount = mount;
    }

    public static LayerDefinition createBodyLayer() {
        MeshDefinition mesh = new MeshDefinition();
        PartDefinition root = mesh.getRoot();

        PartDefinition head = root.addOrReplaceChild("head", CubeListBuilder.create()
                .texOffs(0, 0).addBox(-4.0F, -8.0F, -4.0F, 8.0F, 8.0F, 8.0F), PartPose.offset(0.0F, 0.0F, 0.0F));

        head.addOrReplaceChild("horns", CubeListBuilder.create()
                .texOffs(32, 0).addBox(-4.5F, -12.5F, -1.0F, 2.0F, 5.0F, 2.0F)
                .texOffs(32, 0).addBox(2.5F, -12.5F, -1.0F, 2.0F, 5.0F, 2.0F), PartPose.ZERO);

        head.addOrReplaceChild("halo", CubeListBuilder.create()
                .texOffs(40, 0).addBox(-4.0F, -12.0F, -4.0F, 8.0F, 1.0F, 1.0F)
                .texOffs(40, 0).addBox(-4.0F, -12.0F, 3.0F, 8.0F, 1.0F, 1.0F)
                .texOffs(40, 2).addBox(-4.0F, -12.0F, -3.0F, 1.0F, 1.0F, 6.0F)
                .texOffs(40, 2).addBox(3.0F, -12.0F, -3.0F, 1.0F, 1.0F, 6.0F), PartPose.ZERO);

        head.addOrReplaceChild("crown", CubeListBuilder.create()
                .texOffs(40, 9).addBox(-4.0F, -10.0F, -4.0F, 8.0F, 2.0F, 1.0F)
                .texOffs(40, 9).addBox(-4.0F, -10.0F, 3.0F, 8.0F, 2.0F, 1.0F), PartPose.ZERO);

        PartDefinition body = root.addOrReplaceChild("body", CubeListBuilder.create()
                .texOffs(16, 16).addBox(-4.0F, 0.0F, -2.0F, 8.0F, 12.0F, 4.0F), PartPose.offset(0.0F, 0.0F, 0.0F));

        body.addOrReplaceChild("left_wing", CubeListBuilder.create().texOffs(0, 32).addBox(0.0F, -4.0F, 0.0F, 12.0F, 10.0F, 1.0F), PartPose.offset(2.0F, 2.0F, 2.2F));
        body.addOrReplaceChild("right_wing", CubeListBuilder.create().texOffs(0, 32).addBox(-12.0F, -4.0F, 0.0F, 12.0F, 10.0F, 1.0F), PartPose.offset(-2.0F, 2.0F, 2.2F));
        body.addOrReplaceChild("left_wing_2", CubeListBuilder.create().texOffs(0, 32).addBox(0.0F, -4.0F, 0.0F, 11.0F, 8.0F, 1.0F), PartPose.offset(2.0F, -2.0F, 2.6F));
        body.addOrReplaceChild("right_wing_2", CubeListBuilder.create().texOffs(0, 32).addBox(-11.0F, -4.0F, 0.0F, 11.0F, 8.0F, 1.0F), PartPose.offset(-2.0F, -2.0F, 2.6F));
        body.addOrReplaceChild("left_wing_3", CubeListBuilder.create().texOffs(0, 32).addBox(0.0F, -3.0F, 0.0F, 10.0F, 7.0F, 1.0F), PartPose.offset(2.0F, 6.0F, 2.6F));
        body.addOrReplaceChild("right_wing_3", CubeListBuilder.create().texOffs(0, 32).addBox(-10.0F, -3.0F, 0.0F, 10.0F, 7.0F, 1.0F), PartPose.offset(-2.0F, 6.0F, 2.6F));

        root.addOrReplaceChild("right_arm", CubeListBuilder.create().texOffs(40, 16).addBox(-3.0F, -2.0F, -2.0F, 4.0F, 12.0F, 4.0F), PartPose.offset(-5.0F, 2.0F, 0.0F));
        root.addOrReplaceChild("left_arm", CubeListBuilder.create().texOffs(32, 48).addBox(-1.0F, -2.0F, -2.0F, 4.0F, 12.0F, 4.0F), PartPose.offset(5.0F, 2.0F, 0.0F));
        root.addOrReplaceChild("right_leg", CubeListBuilder.create().texOffs(0, 16).addBox(-2.0F, 0.0F, -2.0F, 4.0F, 12.0F, 4.0F), PartPose.offset(-1.9F, 12.0F, 0.0F));
        root.addOrReplaceChild("left_leg", CubeListBuilder.create().texOffs(16, 48).addBox(-2.0F, 0.0F, -2.0F, 4.0F, 12.0F, 4.0F), PartPose.offset(1.9F, 12.0F, 0.0F));

        // Montaria (Corcel Apocaliptico para os 4 Cavaleiros)
        PartDefinition steed = root.addOrReplaceChild("steed", CubeListBuilder.create()
                .texOffs(0, 32).addBox(-5.0F, 4.0F, -8.0F, 10.0F, 9.0F, 16.0F)
                .texOffs(0, 0).addBox(-2.5F, -4.0F, -12.0F, 5.0F, 9.0F, 6.0F), PartPose.ZERO);
        steed.addOrReplaceChild("steed_fl", CubeListBuilder.create().texOffs(0, 16).addBox(-1.5F, 0.0F, -1.5F, 3.0F, 12.0F, 3.0F), PartPose.offset(-3.5F, 12.0F, -5.5F));
        steed.addOrReplaceChild("steed_fr", CubeListBuilder.create().texOffs(0, 16).addBox(-1.5F, 0.0F, -1.5F, 3.0F, 12.0F, 3.0F), PartPose.offset(3.5F, 12.0F, -5.5F));
        steed.addOrReplaceChild("steed_bl", CubeListBuilder.create().texOffs(0, 16).addBox(-1.5F, 0.0F, -1.5F, 3.0F, 12.0F, 3.0F), PartPose.offset(-3.5F, 12.0F, 5.5F));
        steed.addOrReplaceChild("steed_br", CubeListBuilder.create().texOffs(0, 16).addBox(-1.5F, 0.0F, -1.5F, 3.0F, 12.0F, 3.0F), PartPose.offset(3.5F, 12.0F, 5.5F));

        return LayerDefinition.create(mesh, 64, 64);
    }

    @Override
    public void setupAnim(T entity, float limbSwing, float limbSwingAmount, float ageInTicks, float netHeadYaw, float headPitch) {
        head.yRot = netHeadYaw * ((float) Math.PI / 180F);
        head.xRot = headPitch * ((float) Math.PI / 180F);

        float riderShift = hasMount ? -10.0F : 0.0F;
        head.y = riderShift;
        body.y = riderShift;
        rightArm.y = 2.0F + riderShift;
        leftArm.y = 2.0F + riderShift;
        rightLeg.y = 12.0F + riderShift;
        leftLeg.y = 12.0F + riderShift;

        if (hasMount) {
            rightLeg.xRot = -1.1F; leftLeg.xRot = -1.1F;
            rightLeg.zRot = 0.25F; leftLeg.zRot = -0.25F;
            float gallop = Mth.cos(limbSwing * 0.7F) * 1.1F * limbSwingAmount;
            steedFL.xRot = gallop; steedFR.xRot = -gallop;
            steedBL.xRot = -gallop; steedBR.xRot = gallop;
        } else {
            rightLeg.zRot = 0.0F; leftLeg.zRot = 0.0F;
            rightLeg.xRot = Mth.cos(limbSwing * 0.6662F) * 1.2F * limbSwingAmount;
            leftLeg.xRot = Mth.cos(limbSwing * 0.6662F + (float) Math.PI) * 1.2F * limbSwingAmount;
        }
        rightArm.xRot = Mth.cos(limbSwing * 0.6662F + (float) Math.PI) * 1.0F * limbSwingAmount;
        leftArm.xRot = Mth.cos(limbSwing * 0.6662F) * 1.0F * limbSwingAmount;

        horns.visible = hasHorns;
        halo.visible = hasHalo;
        crown.visible = hasCrown;
        leftWing.visible = hasWings;
        rightWing.visible = hasWings;
        leftWing2.visible = hasSixWings;
        rightWing2.visible = hasSixWings;
        leftWing3.visible = hasSixWings;
        rightWing3.visible = hasSixWings;
        steed.visible = hasMount;

        if (hasHalo) halo.y = Mth.sin(ageInTicks * 0.15F) * 0.6F;
        if (hasWings) {
            float flap = 0.45F + Mth.sin(ageInTicks * 0.25F) * 0.35F;
            leftWing.yRot = -flap; rightWing.yRot = flap;
            if (hasSixWings) {
                leftWing2.yRot = -flap * 0.85F; rightWing2.yRot = flap * 0.85F;
                leftWing2.zRot = -0.35F; rightWing2.zRot = 0.35F;
                leftWing3.yRot = -flap * 0.7F; rightWing3.yRot = flap * 0.7F;
                leftWing3.zRot = 0.35F; rightWing3.zRot = -0.35F;
            }
        }
    }

    @Override
    public void renderToBuffer(PoseStack ps, VertexConsumer vc, int light, int overlay, float r, float g, float b, float a) {
        head.render(ps, vc, light, overlay, r, g, b, a);
        body.render(ps, vc, light, overlay, r, g, b, a);
        rightArm.render(ps, vc, light, overlay, r, g, b, a);
        leftArm.render(ps, vc, light, overlay, r, g, b, a);
        rightLeg.render(ps, vc, light, overlay, r, g, b, a);
        leftLeg.render(ps, vc, light, overlay, r, g, b, a);
        if (hasMount) steed.render(ps, vc, light, overlay, r, g, b, a);
    }
}
""")

write_file("src/main/java/com/apocalipse/client/ApocalypseEntityRenderer.java", """
package com.apocalipse.client;

import com.apocalipse.ApocalipseMod;
import com.mojang.blaze3d.vertex.PoseStack;
import net.minecraft.client.renderer.entity.EntityRendererProvider;
import net.minecraft.client.renderer.entity.MobRenderer;
import net.minecraft.resources.ResourceLocation;
import net.minecraft.world.entity.Mob;

public class ApocalypseEntityRenderer<T extends Mob> extends MobRenderer<T, ApocalypseEntityModel<T>> {
    private final ResourceLocation texture;
    private final float scale;

    public ApocalypseEntityRenderer(EntityRendererProvider.Context ctx, String tex, float scale,
                                    boolean horns, boolean halo, boolean crown, boolean wings, boolean sixWings, boolean mount) {
        super(ctx, new ApocalypseEntityModel<>(ctx.bakeLayer(ApocalypseEntityModel.LAYER), horns, halo, crown, wings, sixWings, mount), 0.5F * scale);
        this.texture = new ResourceLocation(ApocalipseMod.MOD_ID, "textures/entity/" + tex + ".png");
        this.scale = scale;
    }

    @Override
    protected void scale(T entity, PoseStack ps, float partialTick) {
        ps.scale(scale, scale, scale);
    }

    @Override
    public ResourceLocation getTextureLocation(T entity) {
        return texture;
    }
}
""")

write_file("src/main/java/com/apocalipse/client/ApocalypseScreen.java", """
package com.apocalipse.client;

import com.apocalipse.event.ApocalypseEventHandler;
import com.apocalipse.network.ModNetwork;
import com.apocalipse.power.PowerSystem;
import net.minecraft.client.gui.GuiGraphics;
import net.minecraft.client.gui.components.Button;
import net.minecraft.client.gui.screens.Screen;
import net.minecraft.network.chat.Component;

public class ApocalypseScreen extends Screen {
    private int tab = 0; // 0 = Poderes, 1 = Arvore Habilidades, 2 = Transformacoes, 3 = Status

    public ApocalypseScreen() { super(Component.literal("Grimorio do Apocalipse")); }

    @Override
    protected void init() {
        int cx = this.width / 2;
        int top = this.height / 2 - 115;

        addRenderableWidget(Button.builder(Component.literal("Poderes"), b -> { tab = 0; rebuildWidgets(); }).bounds(cx - 158, top + 18, 76, 18).build());
        addRenderableWidget(Button.builder(Component.literal("Habilidades"), b -> { tab = 1; rebuildWidgets(); }).bounds(cx - 79, top + 18, 78, 18).build());
        addRenderableWidget(Button.builder(Component.literal("Formas"), b -> { tab = 2; rebuildWidgets(); }).bounds(cx + 2, top + 18, 76, 18).build());
        addRenderableWidget(Button.builder(Component.literal("Status"), b -> { tab = 3; rebuildWidgets(); }).bounds(cx + 81, top + 18, 76, 18).build());

        if (tab == 0 || tab == 1) {
            for (int i = 0; i < 16; i++) {
                final int idx = i;
                int col = i < 8 ? 0 : 1;
                int row = i % 8;
                int bx = cx - 158 + col * 160;
                int by = top + 46 + row * 20;
                boolean unlocked = ClientApocalypseState.isPowerUnlocked(idx);
                String label;
                if (tab == 0) {
                    label = (ClientApocalypseState.selectedPower == idx ? "> " : "") + PowerSystem.POWER_NAMES[idx] + (unlocked ? "" : " [X]");
                } else {
                    label = (unlocked ? "[OK] " : "[+1pt] ") + PowerSystem.POWER_NAMES[idx] + " N" + PowerSystem.POWER_REQ_LEVEL[idx];
                }
                addRenderableWidget(Button.builder(Component.literal(label), b -> {
                    ModNetwork.CHANNEL.sendToServer(new ModNetwork.ActionPacket(tab == 0 ? 0 : 3, idx));
                    if (tab == 0 && unlocked) ClientApocalypseState.selectedPower = idx;
                    rebuildWidgets();
                }).bounds(bx, by, 155, 18).build());
            }
        } else if (tab == 2) {
            for (int i = 0; i < PowerSystem.TRANSFORM_NAMES.length; i++) {
                final int idx = i;
                int col = i % 2;
                int row = i / 2;
                int bx = cx - 158 + col * 160;
                int by = top + 46 + row * 25;
                String lbl = (ClientApocalypseState.transformation == idx ? "[*] " : "") + PowerSystem.TRANSFORM_NAMES[idx] + " (Nv." + PowerSystem.TRANSFORM_REQ_LEVEL[idx] + ")";
                addRenderableWidget(Button.builder(Component.literal(lbl), b -> {
                    ModNetwork.CHANNEL.sendToServer(new ModNetwork.ActionPacket(1, idx));
                    ClientApocalypseState.transformation = idx;
                    rebuildWidgets();
                }).bounds(bx, by, 155, 22).build());
            }
        }

        addRenderableWidget(Button.builder(Component.literal("Fechar"), b -> onClose()).bounds(cx - 40, top + 210, 80, 18).build());
    }

    @Override
    public void render(GuiGraphics gg, int mouseX, int mouseY, float partialTick) {
        this.renderBackground(gg);
        int cx = this.width / 2;
        int top = this.height / 2 - 115;

        gg.fill(cx - 166, top, cx + 166, top + 234, 0xE0110615);
        gg.renderOutline(cx - 166, top, 332, 234, 0xFFD4A017);
        String header = tab == 1 ? "ARVORE DE HABILIDADES (Pontos: " + ClientApocalypseState.skillPoints + ")" : "GRIMORIO DO APOCALIPSE";
        gg.drawCenteredString(this.font, header, cx, top + 5, 0xFFD700);

        if (tab == 3) {
            int x = cx - 150, y = top + 48;
            gg.drawString(font, "Estado Mundial: " + (ClientApocalypseState.active ? "APOCALIPSE - SELO " + ClientApocalypseState.stage + "/7" : "Em Paz"), x, y, 0xFF5555);
            gg.drawString(font, "Evento Atual: " + ApocalypseEventHandler.translateEvent(ClientApocalypseState.currentEvent), x, y + 14, 0xFFAA00);
            gg.drawString(font, "Nivel: " + ClientApocalypseState.level + " | XP: " + ClientApocalypseState.xp + " | Pontos: " + ClientApocalypseState.skillPoints, x, y + 32, 0x55FFFF);
            gg.drawString(font, "Energia: " + (int) ClientApocalypseState.energy + " / " + (int) ClientApocalypseState.maxEnergy, x, y + 46, 0x33BBFF);
            gg.drawString(font, "Reputacao Celestial: " + ClientApocalypseState.celestialRep, x, y + 64, 0xFFFF88);
            gg.drawString(font, "Reputacao Demoniaca: " + ClientApocalypseState.demonicRep, x, y + 78, 0xFF4444);
            gg.drawString(font, "Corrupcao da Alma: " + ClientApocalypseState.corruption + "%", x, y + 92, 0xCC55FF);
            gg.drawString(font, "Forma Ativa: " + PowerSystem.TRANSFORM_NAMES[ClientApocalypseState.transformation], x, y + 110, 0xFFFFFF);
            gg.drawString(font, "Chefes Derrotados: " + ClientApocalypseState.bossesDefeated + " | Abates: " + ClientApocalypseState.mobsSlain, x, y + 124, 0xCCCCCC);
            String q = ClientApocalypseState.questActive ? "Missao Ativa: " + ClientApocalypseState.questProgress + "/" + ClientApocalypseState.questGoal + " criaturas" : "Fale com um Sobrevivente para missoes!";
            gg.drawString(font, q, x, y + 142, 0x55FF55);
        }

        super.render(gg, mouseX, mouseY, partialTick);
    }

    @Override public boolean isPauseScreen() { return false; }
}
""")

write_file("src/main/java/com/apocalipse/client/ClientEvents.java", """
package com.apocalipse.client;

import com.apocalipse.ApocalipseMod;
import com.apocalipse.entity.ModEntities;
import com.apocalipse.event.ApocalypseEventHandler;
import com.apocalipse.network.ModNetwork;
import com.apocalipse.power.PowerSystem;
import com.apocalipse.world.ModDimensions;
import com.mojang.blaze3d.platform.InputConstants;
import net.minecraft.client.KeyMapping;
import net.minecraft.client.Minecraft;
import net.minecraftforge.api.distmarker.Dist;
import net.minecraftforge.client.event.EntityRenderersEvent;
import net.minecraftforge.client.event.RegisterGuiOverlaysEvent;
import net.minecraftforge.client.event.RegisterKeyMappingsEvent;
import net.minecraftforge.client.event.ViewportEvent;
import net.minecraftforge.event.TickEvent;
import net.minecraftforge.eventbus.api.SubscribeEvent;
import net.minecraftforge.fml.common.Mod;
import org.lwjgl.glfw.GLFW;

public class ClientEvents {
    public static KeyMapping KEY_MENU, KEY_CAST, KEY_TRANSFORM;

    @Mod.EventBusSubscriber(modid = ApocalipseMod.MOD_ID, bus = Mod.EventBusSubscriber.Bus.MOD, value = Dist.CLIENT)
    public static class ModBusEvents {
        @SubscribeEvent
        public static void registerLayers(EntityRenderersEvent.RegisterLayerDefinitions e) {
            e.registerLayerDefinition(ApocalypseEntityModel.LAYER, ApocalypseEntityModel::createBodyLayer);
        }

        @SubscribeEvent
        public static void registerRenderers(EntityRenderersEvent.RegisterRenderers e) {
            // 8 Demonios
            e.registerEntityRenderer(ModEntities.LESSER_DEMON.get(), c -> new ApocalypseEntityRenderer<>(c, "lesser_demon", 1.0F, true, false, false, false, false, false));
            e.registerEntityRenderer(ModEntities.GIANT_DEMON.get(), c -> new ApocalypseEntityRenderer<>(c, "giant_demon", 2.15F, true, false, false, true, false, false));
            e.registerEntityRenderer(ModEntities.FLYING_DEMON.get(), c -> new ApocalypseEntityRenderer<>(c, "flying_demon", 1.05F, true, false, false, true, false, false));
            e.registerEntityRenderer(ModEntities.FIRE_DEMON.get(), c -> new ApocalypseEntityRenderer<>(c, "fire_demon", 1.1F, true, false, false, true, false, false));
            e.registerEntityRenderer(ModEntities.SHADOW_DEMON.get(), c -> new ApocalypseEntityRenderer<>(c, "shadow_demon", 1.05F, true, false, false, true, false, false));
            e.registerEntityRenderer(ModEntities.INVISIBLE_DEMON.get(), c -> new ApocalypseEntityRenderer<>(c, "invisible_demon", 1.0F, true, false, false, false, false, false));
            e.registerEntityRenderer(ModEntities.DEMON_GENERAL.get(), c -> new ApocalypseEntityRenderer<>(c, "demon_general", 1.45F, true, false, true, true, false, false));
            e.registerEntityRenderer(ModEntities.HELL_PRINCE.get(), c -> new ApocalypseEntityRenderer<>(c, "hell_prince", 1.65F, true, false, true, true, false, false));

            // 8 Anjos
            e.registerEntityRenderer(ModEntities.COMMON_ANGEL.get(), c -> new ApocalypseEntityRenderer<>(c, "common_angel", 1.0F, false, true, false, true, false, false));
            e.registerEntityRenderer(ModEntities.WARRIOR_ANGEL.get(), c -> new ApocalypseEntityRenderer<>(c, "warrior_angel", 1.1F, false, true, false, true, false, false));
            e.registerEntityRenderer(ModEntities.ARCHANGEL.get(), c -> new ApocalypseEntityRenderer<>(c, "archangel", 1.35F, false, true, true, true, false, false));
            e.registerEntityRenderer(ModEntities.SERAPHIM.get(), c -> new ApocalypseEntityRenderer<>(c, "seraphim", 1.45F, false, true, false, true, true, false));
            e.registerEntityRenderer(ModEntities.CHERUB.get(), c -> new ApocalypseEntityRenderer<>(c, "cherub", 0.75F, false, true, false, true, false, false));
            e.registerEntityRenderer(ModEntities.GUARDIAN_ANGEL.get(), c -> new ApocalypseEntityRenderer<>(c, "guardian_angel", 1.2F, false, true, false, true, false, false));
            e.registerEntityRenderer(ModEntities.FALLEN_ANGEL.get(), c -> new ApocalypseEntityRenderer<>(c, "fallen_angel", 1.15F, true, false, false, true, false, false));
            e.registerEntityRenderer(ModEntities.CORRUPTED_ANGEL.get(), c -> new ApocalypseEntityRenderer<>(c, "corrupted_angel", 1.2F, true, false, false, true, true, false));

            // 4 Cavaleiros (com Montaria/Corcel 3D!) + 7 Chefes Supremos
            e.registerEntityRenderer(ModEntities.WAR_HORSEMAN.get(), c -> new ApocalypseEntityRenderer<>(c, "war_horseman", 1.25F, true, false, true, false, false, true));
            e.registerEntityRenderer(ModEntities.PESTILENCE_HORSEMAN.get(), c -> new ApocalypseEntityRenderer<>(c, "pestilence_horseman", 1.25F, false, false, true, false, false, true));
            e.registerEntityRenderer(ModEntities.FAMINE_HORSEMAN.get(), c -> new ApocalypseEntityRenderer<>(c, "famine_horseman", 1.25F, false, false, true, false, false, true));
            e.registerEntityRenderer(ModEntities.DEATH_HORSEMAN.get(), c -> new ApocalypseEntityRenderer<>(c, "death_horseman", 1.3F, false, false, true, true, false, true));
            e.registerEntityRenderer(ModEntities.HELL_KING.get(), c -> new ApocalypseEntityRenderer<>(c, "hell_king", 2.25F, true, false, true, true, false, false));
            e.registerEntityRenderer(ModEntities.CELESTIAL_EMPEROR.get(), c -> new ApocalypseEntityRenderer<>(c, "celestial_emperor", 2.15F, false, true, true, true, true, false));
            e.registerEntityRenderer(ModEntities.SUPREME_FALLEN_ANGEL.get(), c -> new ApocalypseEntityRenderer<>(c, "supreme_fallen_angel", 1.9F, true, false, true, true, true, false));
            e.registerEntityRenderer(ModEntities.PRIMORDIAL_DEMON.get(), c -> new ApocalypseEntityRenderer<>(c, "primordial_demon", 2.5F, true, false, true, true, false, false));
            e.registerEntityRenderer(ModEntities.WORLD_DEVOURER.get(), c -> new ApocalypseEntityRenderer<>(c, "world_devourer", 2.65F, true, false, true, true, true, false));
            e.registerEntityRenderer(ModEntities.VOID_ENTITY.get(), c -> new ApocalypseEntityRenderer<>(c, "void_entity", 1.85F, false, true, true, true, false, false));
            e.registerEntityRenderer(ModEntities.APOCALYPSE_HERALD.get(), c -> new ApocalypseEntityRenderer<>(c, "apocalypse_herald", 1.8F, false, true, true, true, true, false));

            // 4 NPCs
            e.registerEntityRenderer(ModEntities.SURVIVOR_NPC.get(), c -> new ApocalypseEntityRenderer<>(c, "survivor_npc", 1.0F, false, false, false, false, false, false));
            e.registerEntityRenderer(ModEntities.DEMON_HUNTER_NPC.get(), c -> new ApocalypseEntityRenderer<>(c, "demon_hunter_npc", 1.05F, false, false, false, false, false, false));
            e.registerEntityRenderer(ModEntities.PRIEST_NPC.get(), c -> new ApocalypseEntityRenderer<>(c, "priest_npc", 1.0F, false, true, false, false, false, false));
            e.registerEntityRenderer(ModEntities.CULTIST_NPC.get(), c -> new ApocalypseEntityRenderer<>(c, "cultist_npc", 1.0F, true, false, false, false, false, false));
        }

        @SubscribeEvent
        public static void registerKeys(RegisterKeyMappingsEvent e) {
            KEY_MENU = new KeyMapping("key.apocalipse.menu", InputConstants.Type.KEYSYM, GLFW.GLFW_KEY_K, "key.categories.apocalipse");
            KEY_CAST = new KeyMapping("key.apocalipse.cast", InputConstants.Type.KEYSYM, GLFW.GLFW_KEY_R, "key.categories.apocalipse");
            KEY_TRANSFORM = new KeyMapping("key.apocalipse.transform", InputConstants.Type.KEYSYM, GLFW.GLFW_KEY_V, "key.categories.apocalipse");
            e.register(KEY_MENU); e.register(KEY_CAST); e.register(KEY_TRANSFORM);
        }

        @SubscribeEvent
        public static void registerOverlays(RegisterGuiOverlaysEvent e) {
            e.registerAboveAll("apocalipse_hud", (gui, gg, partialTick, width, height) -> {
                Minecraft mc = Minecraft.getInstance();
                if (mc.player == null || mc.options.hideGui) return;

                int x = 8, y = 8;
                gg.fill(x - 4, y - 4, x + 168, y + 66, 0xAA100614);
                gg.renderOutline(x - 4, y - 4, 172, 70, ClientApocalypseState.active ? 0xFFCC2222 : 0xFFD4AF37);

                String st = ClientApocalypseState.active ? "APOCALIPSE - SELO " + ClientApocalypseState.stage + "/7" : "APOCALIPSE: EM PAZ";
                gg.drawString(mc.font, st, x, y, ClientApocalypseState.active ? 0xFF4444 : 0xFFD700);
                if (!"NONE".equals(ClientApocalypseState.currentEvent)) {
                    gg.drawString(mc.font, ApocalypseEventHandler.translateEvent(ClientApocalypseState.currentEvent), x, y + 10, 0xFFAA00);
                } else {
                    gg.drawString(mc.font, "Nv." + ClientApocalypseState.level + " | " + PowerSystem.TRANSFORM_NAMES[ClientApocalypseState.transformation], x, y + 10, 0xFFFFFF);
                }

                // Barra de Energia
                float eRatio = Math.max(0.0F, Math.min(1.0F, ClientApocalypseState.energy / Math.max(1.0F, ClientApocalypseState.maxEnergy)));
                gg.fill(x, y + 23, x + 160, y + 30, 0xFF222233);
                gg.fill(x, y + 23, x + (int) (160 * eRatio), y + 30, 0xFF22AAFF);
                gg.drawString(mc.font, "Energia: " + (int) ClientApocalypseState.energy + "/" + (int) ClientApocalypseState.maxEnergy, x, y + 32, 0x88DDFF);

                // Barra de Corrupcao
                float cRatio = ClientApocalypseState.corruption / 100.0F;
                gg.fill(x, y + 43, x + 160, y + 48, 0xFF221122);
                gg.fill(x, y + 43, x + (int) (160 * cRatio), y + 48, 0xFFAA22FF);

                String pName = PowerSystem.POWER_NAMES[Math.max(0, Math.min(PowerSystem.POWER_NAMES.length - 1, ClientApocalypseState.selectedPower))];
                gg.drawString(mc.font, "[R] " + pName, x, y + 52, 0xFFEE88);
            });
        }
    }

    @Mod.EventBusSubscriber(modid = ApocalipseMod.MOD_ID, bus = Mod.EventBusSubscriber.Bus.FORGE, value = Dist.CLIENT)
    public static class ForgeBusEvents {
        @SubscribeEvent
        public static void onClientTick(TickEvent.ClientTickEvent e) {
            if (e.phase != TickEvent.Phase.END) return;
            Minecraft mc = Minecraft.getInstance();
            if (mc.player == null) return;
            while (KEY_MENU != null && KEY_MENU.consumeClick()) mc.setScreen(new ApocalypseScreen());
            while (KEY_CAST != null && KEY_CAST.consumeClick()) ModNetwork.CHANNEL.sendToServer(new ModNetwork.UsePowerPacket(-1));
            while (KEY_TRANSFORM != null && KEY_TRANSFORM.consumeClick()) ModNetwork.CHANNEL.sendToServer(new ModNetwork.ActionPacket(2, 0));
        }

        @SubscribeEvent
        public static void onFogColor(ViewportEvent.ComputeFogColor e) {
            Minecraft mc = Minecraft.getInstance();
            if (mc.level == null) return;
            var dim = mc.level.dimension();
            if (dim.equals(ModDimensions.CELESTIAL)) { e.setRed(0.95F); e.setGreen(0.90F); e.setBlue(0.65F); return; }
            if (dim.equals(ModDimensions.INFERNAL)) { e.setRed(0.55F); e.setGreen(0.10F); e.setBlue(0.05F); return; }
            if (dim.equals(ModDimensions.APOCALYPSE)) { e.setRed(0.45F); e.setGreen(0.04F); e.setBlue(0.06F); return; }

            String ev = ClientApocalypseState.currentEvent;
            if ("BLOOD_MOON".equals(ev) || "DEMON_INVASION".equals(ev) || ClientApocalypseState.stage >= 6) {
                e.setRed(0.55F); e.setGreen(0.06F); e.setBlue(0.08F);
            } else if ("SOLAR_ECLIPSE".equals(ev) || "LUNAR_ECLIPSE".equals(ev)) {
                e.setRed(0.08F); e.setGreen(0.05F); e.setBlue(0.14F);
            } else if ("FIRE_RAIN".equals(ev) || "METEOR_SHOWER".equals(ev)) {
                e.setRed(0.70F); e.setGreen(0.22F); e.setBlue(0.05F);
            } else if ("CELESTIAL_INVASION".equals(ev)) {
                e.setRed(0.95F); e.setGreen(0.88F); e.setBlue(0.55F);
            }
        }
    }
}
""")

# ==============================================================================
# 2. GERADOR DE TEXTURAS PNG EM PIXEL-ART (BLOCOS, ITENS, ARMADURAS, 31 MOBS)
# ==============================================================================

def save_png(path, w, h, pixels):
    os.makedirs(os.path.dirname(path), exist_ok=True)
    raw = bytearray()
    for y in range(h):
        raw.append(0)
        for x in range(w):
            r, g, b, a = pixels[y][x]
            raw.extend((r & 255, g & 255, b & 255, a & 255))
    def chunk(tag, data):
        return struct.pack(">I", len(data)) + tag + data + struct.pack(">I", zlib.crc32(tag + data) & 0xFFFFFFFF)
    ihdr = struct.pack(">IIBBBBB", w, h, 8, 6, 0, 0, 0)
    png = b"\x89PNG\r\n\x1a\n" + chunk(b"IHDR", ihdr) + chunk(b"IDAT", zlib.compress(bytes(raw), 6)) + chunk(b"IEND", b"")
    with open(path, "wb") as f:
        f.write(png)

def shade(c, f):
    return (max(0, min(255, int(c[0]*f))), max(0, min(255, int(c[1]*f))), max(0, min(255, int(c[2]*f))), c[3] if len(c)>3 else 255)

def make_block_tex(name, c1, c2, pattern="stone"):
    px = [[(0,0,0,255)]*16 for _ in range(16)]
    for y in range(16):
        for x in range(16):
            n = ((x*37 + y*17) ^ (x*y)) % 11
            col = shade(c1, 0.85 + n*0.03)
            if pattern == "ore" and ((x+y)%5==0 and (x*y)%3==1):
                col = c2
            elif pattern == "brick" and (y%4==0 or (x + (y//4)*4)%8==0):
                col = c2
            elif pattern == "altar" and (x in (0,15) or y in (0,15) or (4<=x<=11 and 4<=y<=11 and (x in (4,11) or y in (4,11)))):
                col = c2
            elif pattern == "portal":
                d = abs(x-7.5) + abs(y-7.5)
                col = c2 if int(d)%2==0 else c1
                col = (col[0], col[1], col[2], 210)
            px[y][x] = col
    save_png(f"src/main/resources/assets/apocalipse/textures/block/{name}.png", 16, 16, px)

def make_item_tex(name, c1, c2, shape="gem"):
    px = [[(0,0,0,0)]*16 for _ in range(16)]
    if shape == "sword":
        for i in range(4, 15):
            px[15-i][i] = c1
            if i < 14: px[14-i][i] = shade(c1, 1.2)
        for i in range(2, 6): px[15-i][i] = (90, 55, 25, 255)
        for d in range(-2, 3): px[11-d][4+d] = c2
    elif shape == "scythe":
        for i in range(2, 14): px[15-i][i] = (90, 50, 25, 255)
        for x in range(5, 14): px[2][x] = c1; px[3][x] = c2
        for y in range(3, 7): px[y][5] = c1
    elif shape == "spear":
        for i in range(1, 12): px[15-i][i] = c2
        for i in range(11, 15): px[15-i][i] = c1; px[14-i][i] = shade(c1, 1.2)
    elif shape == "staff":
        for i in range(2, 13): px[15-i][i] = (100, 60, 30, 255)
        for y in range(1, 5):
            for x in range(11, 15): px[y][x] = c1 if (x+y)%2==0 else c2
    elif shape == "bow":
        for y in range(2, 14): px[y][5] = (200, 200, 200, 255)
        for i in range(0, 6): px[2+i][6+i] = c1; px[13-i][6+i] = c1
        px[7][11] = c2; px[8][11] = c2
    elif shape == "armor":
        for y in range(3, 14):
            for x in range(3, 13):
                if (x in (3,12) or y in (3,13)): px[y][x] = c2
                else: px[y][x] = c1
    elif shape == "key":
        for y in range(3, 8):
            for x in range(3, 8):
                if x in (3,7) or y in (3,7): px[y][x] = c1
        for i in range(7, 14): px[i][i] = c2
        px[12][14] = c1; px[14][12] = c1
    elif shape == "book":
        for y in range(2, 14):
            for x in range(3, 13):
                px[y][x] = c2 if (x==3 or y in (2,13) or (6<=x<=9 and 6<=y<=9)) else c1
    else: # gem/seal/ingot/relic
        for y in range(3, 13):
            for x in range(3, 13):
                if abs(x-7.5) + abs(y-7.5) <= 5.5:
                    px[y][x] = c2 if abs(x-7.5)+abs(y-7.5) <= 2.5 else c1
    save_png(f"src/main/resources/assets/apocalipse/textures/item/{name}.png", 16, 16, px)

def make_armor_layers(name, c1, c2):
    for layer in (1, 2):
        px = [[(0,0,0,0)]*64 for _ in range(32)]
        for y in range(32):
            for x in range(64):
                col = c2 if (x%6==0 or y%6==0) else c1
                px[y][x] = col
        save_png(f"src/main/resources/assets/apocalipse/textures/models/armor/{name}_layer_{layer}.png", 64, 32, px)

def make_entity_skin(name, skin, armor, eye, accent):
    px = [[skin]*64 for _ in range(64)]
    for y in range(16, 32):
        for x in range(64): px[y][x] = armor if (x+y)%4 != 0 else shade(armor, 0.85)
    for y in range(32, 48):
        for x in range(64): px[y][x] = accent if (x+y)%3 != 0 else shade(accent, 0.8)
    for y in range(48, 64):
        for x in range(64): px[y][x] = shade(armor, 0.9)
    # Rosto & Olhos brilhantes (8..16, 8..16)
    for y in range(8, 16):
        for x in range(8, 16): px[y][x] = skin
    px[11][9] = eye; px[11][10] = eye; px[11][13] = eye; px[11][14] = eye
    # Chifres / Aureola / Coroa (32..64, 0..16)
    for y in range(0, 16):
        for x in range(32, 64): px[y][x] = accent
    save_png(f"src/main/resources/assets/apocalipse/textures/entity/{name}.png", 64, 64, px)

# Blocos (12)
BLOCKS_DEF = [
    ("celestial_ore", (125,125,135,255), (255,225,90,255), "ore"),
    ("infernal_ore", (90,35,35,255), (255,95,20,255), "ore"),
    ("apocalypse_crystal_ore", (45,35,55,255), (190,60,255,255), "ore"),
    ("sacred_stone", (235,232,220,255), (245,205,70,255), "brick"),
    ("infernal_stone", (55,22,22,255), (180,45,15,255), "brick"),
    ("corrupted_earth", (32,20,38,255), (90,25,110,255), "stone"),
    ("apocalypse_brick", (45,12,18,255), (150,20,30,255), "brick"),
    ("summoning_altar", (28,15,35,255), (240,180,30,255), "altar"),
    ("survivor_beacon", (40,180,240,255), (240,250,255,255), "altar"),
    ("celestial_portal_block", (255,230,110,255), (255,255,220,255), "portal"),
    ("infernal_portal_block", (220,45,10,255), (255,150,30,255), "portal"),
    ("apocalypse_portal_block", (140,20,180,255), (240,30,60,255), "portal"),
]
for bname, c1, c2, pat in BLOCKS_DEF:
    make_block_tex(bname, c1, c2, pat)
    write_json(f"src/main/resources/assets/apocalipse/blockstates/{bname}.json",
               {"variants": {"": {"model": f"apocalipse:block/{bname}"}}})
    write_json(f"src/main/resources/assets/apocalipse/models/block/{bname}.json",
               {"parent": "minecraft:block/cube_all", "textures": {"all": f"apocalipse:block/{bname}"}})
    write_json(f"src/main/resources/assets/apocalipse/models/item/{bname}.json",
               {"parent": f"apocalipse:block/{bname}"})
    drop = "apocalipse:apocalypse_crystal" if bname == "apocalypse_crystal_ore" else f"apocalipse:{bname}"
    write_json(f"src/main/resources/data/apocalipse/loot_tables/blocks/{bname}.json", {
        "type": "minecraft:block",
        "pools": [{"rolls": 1, "entries": [{"type": "minecraft:item", "name": drop}], "conditions": [{"condition": "minecraft:survives_explosion"}]}]
    })

# Itens (Materiais, Selos, Chaves, Armas, Armaduras)
ITEMS_DEF = [
    ("celestial_ingot", (255,230,100,255), (255,255,220,255), "gem", "generated"),
    ("infernal_ingot", (200,40,15,255), (255,140,30,255), "gem", "generated"),
    ("apocalypse_crystal", (170,40,240,255), (255,80,120,255), "gem", "generated"),
    ("celestial_fragment", (230,240,255,255), (255,220,80,255), "gem", "generated"),
    ("infernal_essence", (150,20,20,255), (255,100,20,255), "gem", "generated"),
    ("divine_relic", (255,225,70,255), (120,240,255,255), "gem", "generated"),
    ("cursed_artifact", (70,10,90,255), (230,20,60,255), "gem", "generated"),
    ("world_devourer_relic", (30,5,60,255), (230,40,255,255), "gem", "generated"),
    ("elixir_purification", (120,235,255,255), (255,250,170,255), "gem", "generated"),
    ("elixir_chaos", (180,15,35,255), (255,120,10,255), "gem", "generated"),
    ("apocalypse_grimoire", (90,15,25,255), (255,210,60,255), "book", "generated"),
    ("apocalypse_seal", (170,15,15,255), (255,220,70,255), "gem", "generated"),
    ("war_seal", (210,25,15,255), (255,160,40,255), "gem", "generated"),
    ("pestilence_seal", (70,160,30,255), (180,255,60,255), "gem", "generated"),
    ("famine_seal", (140,100,40,255), (230,200,90,255), "gem", "generated"),
    ("death_seal", (35,35,55,255), (130,255,220,255), "gem", "generated"),
    ("hell_king_seal", (130,10,10,255), (255,180,20,255), "gem", "generated"),
    ("celestial_emperor_seal", (250,250,255,255), (255,215,0,255), "gem", "generated"),
    ("supreme_fallen_seal", (55,10,45,255), (255,30,90,255), "gem", "generated"),
    ("primordial_demon_seal", (110,15,0,255), (255,100,0,255), "gem", "generated"),
    ("world_devourer_seal", (40,0,70,255), (210,0,255,255), "gem", "generated"),
    ("void_entity_seal", (15,20,55,255), (40,210,255,255), "gem", "generated"),
    ("apocalypse_herald_seal", (130,55,10,255), (255,245,80,255), "gem", "generated"),
    ("celestial_key", (255,230,90,255), (255,255,230,255), "key", "generated"),
    ("infernal_key", (220,45,15,255), (255,160,30,255), "key", "generated"),
    ("apocalypse_key", (160,25,210,255), (255,40,70,255), "key", "generated"),
    ("angelic_sword", (245,245,255,255), (255,215,60,255), "sword", "handheld"),
    ("demonic_sword", (190,20,20,255), (255,120,20,255), "sword", "handheld"),
    ("celestial_spear", (255,230,110,255), (170,235,255,255), "spear", "handheld"),
    ("demonic_scythe", (160,20,30,255), (60,10,15,255), "scythe", "handheld"),
    ("war_sword", (255,55,20,255), (255,210,40,255), "sword", "handheld"),
    ("famine_scythe", (190,155,70,255), (90,65,30,255), "scythe", "handheld"),
    ("death_scythe", (40,45,65,255), (120,255,220,255), "scythe", "handheld"),
    ("hell_king_blade", (255,90,10,255), (255,220,40,255), "sword", "handheld"),
    ("celestial_emperor_spear", (255,250,220,255), (255,205,30,255), "spear", "handheld"),
    ("fallen_sword", (75,20,90,255), (240,20,70,255), "sword", "handheld"),
    ("primordial_greatsword", (160,15,5,255), (255,130,15,255), "sword", "handheld"),
    ("void_scythe", (25,15,70,255), (70,220,255,255), "scythe", "handheld"),
    ("pestilence_bow", (110,190,40,255), (180,255,70,255), "bow", "handheld"),
    ("sacred_staff", (255,235,120,255), (120,230,255,255), "staff", "handheld"),
    ("infernal_staff", (235,50,15,255), (255,180,30,255), "staff", "handheld"),
    ("apocalypse_staff", (180,30,240,255), (255,50,70,255), "staff", "handheld"),
]
ARMOR_SETS = [
    ("angelic", (245,245,255,255), (255,215,55,255)),
    ("demonic", (85,15,18,255), (245,85,20,255)),
    ("archangel", (255,245,190,255), (80,220,255,255)),
    ("fallen", (40,30,55,255), (210,20,65,255)),
    ("horseman", (35,20,30,255), (220,175,40,255)),
]
for aset, c1, c2 in ARMOR_SETS:
    make_armor_layers(aset, c1, c2)
    for piece in ("helmet", "chestplate", "leggings", "boots"):
        ITEMS_DEF.append((f"{aset}_{piece}", c1, c2, "armor", "generated"))

for iname, c1, c2, shp, parent in ITEMS_DEF:
    make_item_tex(iname, c1, c2, shp)
    write_json(f"src/main/resources/assets/apocalipse/models/item/{iname}.json",
               {"parent": f"minecraft:item/{parent}", "textures": {"layer0": f"apocalipse:item/{iname}"}})

# 31 Entidades: Skins 64x64 + Spawn Egg Models
ENTITIES_DEF = [
    ("lesser_demon", (130,25,25,255), (65,12,12,255), (255,220,40,255), (200,50,20,255)),
    ("giant_demon", (95,12,12,255), (45,10,10,255), (255,150,20,255), (170,30,10,255)),
    ("flying_demon", (110,15,40,255), (50,10,25,255), (255,80,140,255), (180,25,70,255)),
    ("fire_demon", (200,55,10,255), (120,25,5,255), (255,245,100,255), (255,130,20,255)),
    ("shadow_demon", (28,16,42,255), (15,10,24,255), (190,70,255,255), (90,30,140,255)),
    ("invisible_demon", (55,55,80,255), (35,35,55,255), (180,220,255,255), (120,120,160,255)),
    ("demon_general", (80,10,15,255), (35,30,35,255), (255,60,20,255), (220,175,40,255)),
    ("hell_prince", (105,10,35,255), (45,5,20,255), (255,200,30,255), (255,95,25,255)),
    ("common_angel", (250,230,210,255), (245,245,255,255), (120,210,255,255), (255,225,80,255)),
    ("warrior_angel", (245,225,200,255), (235,240,255,255), (255,215,40,255), (255,210,50,255)),
    ("archangel", (255,240,215,255), (255,245,210,255), (80,230,255,255), (255,200,30,255)),
    ("seraphim", (255,250,235,255), (255,240,180,255), (0,235,255,255), (255,235,100,255)),
    ("cherub", (255,230,225,255), (255,245,250,255), (255,215,80,255), (255,220,130,255)),
    ("guardian_angel", (240,230,215,255), (210,230,255,255), (60,180,255,255), (240,205,60,255)),
    ("fallen_angel", (75,65,85,255), (35,28,45,255), (235,20,60,255), (110,15,35,255)),
    ("corrupted_angel", (55,35,70,255), (28,15,40,255), (220,40,255,255), (140,20,180,255)),
    ("war_horseman", (160,20,15,255), (90,15,15,255), (255,220,30,255), (235,60,20,255)),
    ("pestilence_horseman", (90,130,50,255), (45,70,25,255), (180,255,40,255), (110,180,40,255)),
    ("famine_horseman", (130,105,70,255), (55,40,25,255), (245,210,70,255), (170,135,55,255)),
    ("death_horseman", (35,40,50,255), (18,20,28,255), (110,255,220,255), (90,190,180,255)),
    ("hell_king", (120,10,10,255), (45,5,5,255), (255,200,20,255), (255,130,15,255)),
    ("celestial_emperor", (255,250,235,255), (255,245,200,255), (255,220,40,255), (255,215,30,255)),
    ("supreme_fallen_angel", (55,15,50,255), (25,10,30,255), (255,20,90,255), (200,20,75,255)),
    ("primordial_demon", (85,10,5,255), (30,8,8,255), (255,100,10,255), (220,55,10,255)),
    ("world_devourer", (35,8,55,255), (15,5,28,255), (230,30,255,255), (150,20,220,255)),
    ("void_entity", (15,15,40,255), (8,10,25,255), (30,220,255,255), (50,130,255,255)),
    ("apocalypse_herald", (105,40,15,255), (45,15,10,255), (255,245,60,255), (230,175,30,255)),
    ("survivor_npc", (220,180,145,255), (60,95,140,255), (40,60,90,255), (120,90,60,255)),
    ("demon_hunter_npc", (215,175,140,255), (40,35,45,255), (210,30,30,255), (160,25,30,255)),
    ("priest_npc", (235,200,165,255), (240,240,245,255), (60,130,210,255), (245,205,60,255)),
    ("cultist_npc", (140,115,130,255), (55,12,65,255), (230,20,40,255), (170,20,45,255)),
]
for ename, sk, ar, ey, ac in ENTITIES_DEF:
    make_entity_skin(ename, sk, ar, ey, ac)
    write_json(f"src/main/resources/assets/apocalipse/models/item/{ename}_spawn_egg.json",
               {"parent": "minecraft:item/template_spawn_egg"})

# ==============================================================================
# 3. 3 DIMENSOES COMPLETAS, BIOMAS, MINERIOS, ESTRUTURAS E SPAWNS
# ==============================================================================

write_json("src/main/resources/data/apocalipse/dimension_type/celestial.json", {
    "ultrawarm": False, "natural": True, "piglin_safe": False, "respawn_anchor_works": True, "bed_works": True,
    "has_raids": False, "has_skylight": True, "has_ceiling": False, "coordinate_scale": 1.0, "ambient_light": 0.6,
    "fixed_time": 6000, "logical_height": 256, "effects": "minecraft:overworld", "infiniburn": "#minecraft:infiniburn_overworld",
    "min_y": 0, "height": 256, "monster_spawn_light_level": 7, "monster_spawn_block_light_limit": 0
})
write_json("src/main/resources/data/apocalipse/dimension_type/infernal.json", {
    "ultrawarm": True, "natural": False, "piglin_safe": True, "respawn_anchor_works": True, "bed_works": False,
    "has_raids": False, "has_skylight": False, "has_ceiling": True, "coordinate_scale": 4.0, "ambient_light": 0.2,
    "logical_height": 128, "effects": "minecraft:the_nether", "infiniburn": "#minecraft:infiniburn_nether",
    "min_y": 0, "height": 256, "monster_spawn_light_level": 11, "monster_spawn_block_light_limit": 15
})
write_json("src/main/resources/data/apocalipse/dimension_type/apocalypse.json", {
    "ultrawarm": False, "natural": True, "piglin_safe": False, "respawn_anchor_works": True, "bed_works": False,
    "has_raids": True, "has_skylight": True, "has_ceiling": False, "coordinate_scale": 1.0, "ambient_light": 0.12,
    "logical_height": 384, "effects": "minecraft:overworld", "infiniburn": "#minecraft:infiniburn_overworld",
    "min_y": -64, "height": 384, "monster_spawn_light_level": 15, "monster_spawn_block_light_limit": 15
})

write_json("src/main/resources/data/apocalipse/dimension/celestial.json", {
    "type": "apocalipse:celestial",
    "generator": {"type": "minecraft:noise", "settings": "minecraft:floating_islands",
                  "biome_source": {"type": "minecraft:fixed", "biome": "apocalipse:celestial_heights"}}
})
write_json("src/main/resources/data/apocalipse/dimension/infernal.json", {
    "type": "apocalipse:infernal",
    "generator": {"type": "minecraft:noise", "settings": "minecraft:nether",
                  "biome_source": {"type": "minecraft:fixed", "biome": "apocalipse:infernal_wastes"}}
})
write_json("src/main/resources/data/apocalipse/dimension/apocalypse.json", {
    "type": "apocalipse:apocalypse",
    "generator": {"type": "minecraft:noise", "settings": "minecraft:overworld",
                  "biome_source": {"type": "minecraft:fixed", "biome": "apocalipse:apocalypse_ruins"}}
})

def make_biome(name, temp, sky, fog, water, grass, monsters, creatures):
    write_json(f"src/main/resources/data/apocalipse/worldgen/biome/{name}.json", {
        "has_precipitation": False, "temperature": temp, "downfall": 0.2,
        "effects": {"sky_color": sky, "fog_color": fog, "water_color": water, "water_fog_color": water,
                    "grass_color": grass, "foliage_color": grass},
        "carvers": {}, "features": [],
        "spawners": {"monster": monsters, "creature": creatures, "ambient": [], "axolotls": [], "misc": [],
                     "underground_water_creature": [], "water_ambient": [], "water_creature": []},
        "spawn_costs": {}
    })

make_biome("celestial_heights", 0.8, 16773035, 16771760, 5563647, 13434770, [], [
    {"type": "apocalipse:common_angel", "weight": 35, "minCount": 1, "maxCount": 3},
    {"type": "apocalipse:warrior_angel", "weight": 28, "minCount": 1, "maxCount": 2},
    {"type": "apocalipse:cherub", "weight": 22, "minCount": 1, "maxCount": 3},
    {"type": "apocalipse:guardian_angel", "weight": 15, "minCount": 1, "maxCount": 2},
    {"type": "apocalipse:archangel", "weight": 10, "minCount": 1, "maxCount": 1},
    {"type": "apocalipse:seraphim", "weight": 6, "minCount": 1, "maxCount": 1},
])
make_biome("infernal_wastes", 2.0, 5898240, 4587520, 11141120, 5898240, [
    {"type": "apocalipse:lesser_demon", "weight": 45, "minCount": 2, "maxCount": 4},
    {"type": "apocalipse:fire_demon", "weight": 30, "minCount": 1, "maxCount": 3},
    {"type": "apocalipse:flying_demon", "weight": 24, "minCount": 1, "maxCount": 2},
    {"type": "apocalipse:giant_demon", "weight": 14, "minCount": 1, "maxCount": 1},
    {"type": "apocalipse:demon_general", "weight": 8, "minCount": 1, "maxCount": 1},
    {"type": "apocalipse:hell_prince", "weight": 4, "minCount": 1, "maxCount": 1},
], [])
make_biome("apocalypse_ruins", 0.5, 6291456, 4718592, 4194320, 4602418, [
    {"type": "apocalipse:shadow_demon", "weight": 35, "minCount": 1, "maxCount": 3},
    {"type": "apocalipse:invisible_demon", "weight": 20, "minCount": 1, "maxCount": 2},
    {"type": "apocalipse:fallen_angel", "weight": 26, "minCount": 1, "maxCount": 2},
    {"type": "apocalipse:corrupted_angel", "weight": 18, "minCount": 1, "maxCount": 2},
    {"type": "apocalipse:cultist_npc", "weight": 22, "minCount": 1, "maxCount": 3},
    {"type": "apocalipse:giant_demon", "weight": 10, "minCount": 1, "maxCount": 1},
], [
    {"type": "apocalipse:survivor_npc", "weight": 12, "minCount": 1, "maxCount": 2},
    {"type": "apocalipse:demon_hunter_npc", "weight": 10, "minCount": 1, "maxCount": 1},
])

# Minerios & Estruturas
for ore, count in [("celestial_ore", 7), ("infernal_ore", 7), ("apocalypse_crystal_ore", 5)]:
    write_json(f"src/main/resources/data/apocalipse/worldgen/configured_feature/{ore}.json", {
        "type": "minecraft:ore",
        "config": {"size": 6, "discard_chance_on_air_exposure": 0.0, "targets": [
            {"target": {"predicate_type": "minecraft:tag_match", "tag": "minecraft:stone_ore_replaceables"}, "state": {"Name": f"apocalipse:{ore}"}},
            {"target": {"predicate_type": "minecraft:tag_match", "tag": "minecraft:deepslate_ore_replaceables"}, "state": {"Name": f"apocalipse:{ore}"}},
            {"target": {"predicate_type": "minecraft:block_match", "block": "minecraft:netherrack"}, "state": {"Name": f"apocalipse:{ore}"}},
        ]}
    })
    write_json(f"src/main/resources/data/apocalipse/worldgen/placed_feature/{ore}_placed.json", {
        "feature": f"apocalipse:{ore}",
        "placement": [
            {"type": "minecraft:count", "count": count},
            {"type": "minecraft:in_square"},
            {"type": "minecraft:height_range", "height": {"type": "minecraft:uniform", "min_inclusive": {"absolute": -48}, "max_inclusive": {"absolute": 120}}},
            {"type": "minecraft:biome"}
        ]
    })

write_json("src/main/resources/data/apocalipse/worldgen/configured_feature/apocalypse_structure.json",
           {"type": "apocalipse:apocalypse_structure", "config": {}})
write_json("src/main/resources/data/apocalipse/worldgen/placed_feature/apocalypse_structure_placed.json", {
    "feature": "apocalipse:apocalypse_structure",
    "placement": [
        {"type": "minecraft:rarity_filter", "chance": 48},
        {"type": "minecraft:in_square"},
        {"type": "minecraft:heightmap", "heightmap": "WORLD_SURFACE_WG"},
        {"type": "minecraft:biome"}
    ]
})

write_json("src/main/resources/data/apocalipse/forge/biome_modifier/ores_overworld.json", {
    "type": "forge:add_features", "biomes": "#minecraft:is_overworld",
    "features": ["apocalipse:celestial_ore_placed", "apocalipse:infernal_ore_placed", "apocalipse:apocalypse_crystal_ore_placed"],
    "step": "underground_ores"
})
write_json("src/main/resources/data/apocalipse/forge/biome_modifier/structures_overworld.json", {
    "type": "forge:add_features", "biomes": "#minecraft:is_overworld",
    "features": ["apocalipse:apocalypse_structure_placed"], "step": "surface_structures"
})
write_json("src/main/resources/data/apocalipse/forge/biome_modifier/custom_dims_features.json", {
    "type": "forge:add_features",
    "biomes": ["apocalipse:celestial_heights", "apocalipse:infernal_wastes", "apocalipse:apocalypse_ruins"],
    "features": ["apocalipse:celestial_ore_placed", "apocalipse:infernal_ore_placed", "apocalipse:apocalypse_crystal_ore_placed", "apocalipse:apocalypse_structure_placed"],
    "step": "surface_structures"
})
write_json("src/main/resources/data/apocalipse/forge/biome_modifier/overworld_spawns.json", {
    "type": "forge:add_spawns", "biomes": "#minecraft:is_overworld",
    "spawners": [
        {"type": "apocalipse:lesser_demon", "weight": 20, "minCount": 1, "maxCount": 2},
        {"type": "apocalipse:shadow_demon", "weight": 14, "minCount": 1, "maxCount": 2},
        {"type": "apocalipse:invisible_demon", "weight": 8, "minCount": 1, "maxCount": 1},
        {"type": "apocalipse:cultist_npc", "weight": 12, "minCount": 1, "maxCount": 2},
        {"type": "apocalipse:fallen_angel", "weight": 7, "minCount": 1, "maxCount": 1}
    ]
})

# ==============================================================================
# 4. RECEITAS DE FORJA, CRAFTING E CONQUISTAS
# ==============================================================================

def smelt(name, ing, res):
    write_json(f"src/main/resources/data/apocalipse/recipes/{name}.json", {
        "type": "minecraft:smelting", "ingredient": {"item": ing}, "result": res, "experience": 1.5, "cookingtime": 200
    })
def shaped(name, pat, key, res, cnt=1):
    write_json(f"src/main/resources/data/apocalipse/recipes/{name}.json", {
        "type": "minecraft:crafting_shaped", "pattern": pat,
        "key": {k: {"item": v} for k, v in key.items()}, "result": {"item": res, "count": cnt}
    })

smelt("celestial_ingot_smelt", "apocalipse:celestial_ore", "apocalipse:celestial_ingot")
smelt("infernal_ingot_smelt", "apocalipse:infernal_ore", "apocalipse:infernal_ingot")

shaped("apocalypse_grimoire", [" C ", "GBI", " C "], {"C":"apocalipse:apocalypse_crystal","G":"apocalipse:celestial_ingot","I":"apocalipse:infernal_ingot","B":"minecraft:book"}, "apocalipse:apocalypse_grimoire")
shaped("summoning_altar", ["OCO", "OAO", "OOO"], {"O":"minecraft:obsidian","C":"apocalipse:apocalypse_crystal","A":"minecraft:gold_block"}, "apocalipse:summoning_altar")
shaped("survivor_beacon", ["GGG", "GCG", "SSS"], {"G":"minecraft:glass","C":"apocalipse:celestial_ingot","S":"apocalipse:sacred_stone"}, "apocalipse:survivor_beacon")
shaped("apocalypse_seal", [" I ", "ICI", " I "], {"I":"apocalipse:infernal_ingot","C":"apocalipse:apocalypse_crystal"}, "apocalipse:apocalypse_seal")
shaped("celestial_key", [" GG", " CG", "S  "], {"G":"apocalipse:celestial_ingot","C":"apocalipse:apocalypse_crystal","S":"minecraft:stick"}, "apocalipse:celestial_key")
shaped("infernal_key", [" II", " CI", "S  "], {"I":"apocalipse:infernal_ingot","C":"apocalipse:apocalypse_crystal","S":"minecraft:blaze_rod"}, "apocalipse:infernal_key")
shaped("apocalypse_key", [" CC", " GC", "S  "], {"C":"apocalipse:apocalypse_crystal","G":"minecraft:nether_star","S":"minecraft:blaze_rod"}, "apocalipse:apocalypse_key")
shaped("angelic_sword", [" C ", " C ", " S "], {"C":"apocalipse:celestial_ingot","S":"minecraft:stick"}, "apocalipse:angelic_sword")
shaped("demonic_sword", [" I ", " I ", " B "], {"I":"apocalipse:infernal_ingot","B":"minecraft:blaze_rod"}, "apocalipse:demonic_sword")
shaped("sacred_staff", [" C ", " S ", " S "], {"C":"apocalipse:celestial_ingot","S":"minecraft:stick"}, "apocalipse:sacred_staff")
shaped("infernal_staff", [" I ", " B ", " B "], {"I":"apocalipse:infernal_ingot","B":"minecraft:blaze_rod"}, "apocalipse:infernal_staff")
shaped("war_seal", ["IRI", "RCR", "IRI"], {"I":"apocalipse:infernal_ingot","R":"minecraft:blaze_powder","C":"apocalipse:apocalypse_crystal"}, "apocalipse:war_seal")
shaped("pestilence_seal", ["ISI", "SCS", "ISI"], {"I":"apocalipse:infernal_ingot","S":"minecraft:spider_eye","C":"apocalipse:apocalypse_crystal"}, "apocalipse:pestilence_seal")
shaped("famine_seal", ["IBI", "BCB", "IBI"], {"I":"apocalipse:infernal_ingot","B":"minecraft:bone","C":"apocalipse:apocalypse_crystal"}, "apocalipse:famine_seal")
shaped("death_seal", ["IWI", "WCW", "IWI"], {"I":"apocalipse:infernal_ingot","W":"minecraft:wither_skeleton_skull","C":"apocalipse:apocalypse_crystal"}, "apocalipse:death_seal")
shaped("hell_king_seal", ["III", "ICI", "III"], {"I":"apocalipse:infernal_ingot","C":"apocalipse:apocalypse_crystal"}, "apocalipse:hell_king_seal")
shaped("celestial_emperor_seal", ["GGG", "GCG", "GGG"], {"G":"apocalipse:celestial_ingot","C":"apocalipse:apocalypse_crystal"}, "apocalipse:celestial_emperor_seal")

for aset, mat in [("angelic","apocalipse:celestial_ingot"), ("demonic","apocalipse:infernal_ingot"), ("horseman","apocalipse:apocalypse_crystal")]:
    shaped(f"{aset}_helmet", ["MMM", "M M"], {"M":mat}, f"apocalipse:{aset}_helmet")
    shaped(f"{aset}_chestplate", ["M M", "MMM", "MMM"], {"M":mat}, f"apocalipse:{aset}_chestplate")
    shaped(f"{aset}_leggings", ["MMM", "M M", "M M"], {"M":mat}, f"apocalipse:{aset}_leggings")
    shaped(f"{aset}_boots", ["M M", "M M"], {"M":mat}, f"apocalipse:{aset}_boots")

# Conquistas (Advancements)
write_json("src/main/resources/data/apocalipse/advancements/root.json", {
    "display": {"icon": {"item": "apocalipse:apocalypse_seal"}, "title": "O Inicio do Fim",
                "description": "Adentre o universo de Apocalipse: Os Sete Selos", "frame": "task",
                "background": "apocalipse:textures/block/apocalypse_brick.png", "show_toast": True, "announce_to_chat": True},
    "criteria": {"tick": {"trigger": "minecraft:tick"}}
})
write_json("src/main/resources/data/apocalipse/advancements/grimoire.json", {
    "parent": "apocalipse:root",
    "display": {"icon": {"item": "apocalipse:apocalypse_grimoire"}, "title": "Grimorio Sobrenatural",
                "description": "Obtenha o Grimorio do Apocalipse e desperte seus poderes", "frame": "goal"},
    "criteria": {"has": {"trigger": "minecraft:inventory_changed", "conditions": {"items": [{"items": ["apocalipse:apocalypse_grimoire"]}]}}}
})
write_json("src/main/resources/data/apocalipse/advancements/horseman_weapon.json", {
    "parent": "apocalipse:grimoire",
    "display": {"icon": {"item": "apocalipse:death_scythe"}, "title": "Lenda dos Cavaleiros",
                "description": "Conquiste a arma de um Cavaleiro do Apocalipse", "frame": "challenge"},
    "criteria": {"has": {"trigger": "minecraft:inventory_changed", "conditions": {"items": [{"items": ["apocalipse:war_sword","apocalipse:pestilence_bow","apocalipse:famine_scythe","apocalipse:death_scythe"]}]}}}
})

# ==============================================================================
# 5. TRADUCOES PT-BR E EN-US + 10 SONS OGG REAIS
# ==============================================================================

LANG = {
    "itemGroup.apocalipse": "Apocalipse: Os Sete Selos",
    "key.categories.apocalipse": "Apocalipse: Os Sete Selos",
    "key.apocalipse.menu": "Abrir Grimorio / Menu Sobrenatural",
    "key.apocalipse.cast": "Lancar Poder Equipado",
    "key.apocalipse.transform": "Alternar Transformacao Rapida",
    "block.apocalipse.celestial_ore": "Minerio Celestial",
    "block.apocalipse.infernal_ore": "Minerio Infernal",
    "block.apocalipse.apocalypse_crystal_ore": "Minerio de Cristal do Apocalipse",
    "block.apocalipse.sacred_stone": "Pedra Sagrada",
    "block.apocalipse.infernal_stone": "Pedra Infernal",
    "block.apocalipse.corrupted_earth": "Terra Corrompida",
    "block.apocalipse.apocalypse_brick": "Tijolo do Apocalipse",
    "block.apocalipse.summoning_altar": "Altar de Invocacao",
    "block.apocalipse.survivor_beacon": "Farol dos Sobreviventes",
    "block.apocalipse.celestial_portal_block": "Portal Celestial",
    "block.apocalipse.infernal_portal_block": "Portal Infernal",
    "block.apocalipse.apocalypse_portal_block": "Portal do Apocalipse",
    "item.apocalipse.celestial_ingot": "Lingote Celestial",
    "item.apocalipse.infernal_ingot": "Lingote Infernal",
    "item.apocalipse.apocalypse_crystal": "Cristal do Apocalipse",
    "item.apocalipse.celestial_fragment": "Fragmento Celestial",
    "item.apocalipse.infernal_essence": "Essencia Infernal",
    "item.apocalipse.divine_relic": "Reliquia Divina",
    "item.apocalipse.cursed_artifact": "Artefato Amaldicoado",
    "item.apocalipse.world_devourer_relic": "Coracao do Devorador de Mundos",
    "item.apocalipse.elixir_purification": "Elixir da Purificacao",
    "item.apocalipse.elixir_chaos": "Elixir do Caos",
    "item.apocalipse.apocalypse_grimoire": "Grimorio do Apocalipse",
    "item.apocalipse.apocalypse_seal": "Selo do Apocalipse",
    "item.apocalipse.war_seal": "Selo da Guerra",
    "item.apocalipse.pestilence_seal": "Selo da Peste",
    "item.apocalipse.famine_seal": "Selo da Fome",
    "item.apocalipse.death_seal": "Selo da Morte",
    "item.apocalipse.hell_king_seal": "Selo do Rei do Inferno",
    "item.apocalipse.celestial_emperor_seal": "Selo do Imperador Celestial",
    "item.apocalipse.supreme_fallen_seal": "Selo do Anjo Caido Supremo",
    "item.apocalipse.primordial_demon_seal": "Selo do Demonio Primordial",
    "item.apocalipse.world_devourer_seal": "Selo do Devorador de Mundos",
    "item.apocalipse.void_entity_seal": "Selo da Entidade do Vazio",
    "item.apocalipse.apocalypse_herald_seal": "Selo do Arauto do Apocalipse",
    "item.apocalipse.celestial_key": "Chave Celestial",
    "item.apocalipse.infernal_key": "Chave Infernal",
    "item.apocalipse.apocalypse_key": "Chave do Apocalipse",
    "item.apocalipse.angelic_sword": "Espada Angelical",
    "item.apocalipse.demonic_sword": "Espada Demoniaca",
    "item.apocalipse.celestial_spear": "Lanca Celestial",
    "item.apocalipse.demonic_scythe": "Foice Demoniaca",
    "item.apocalipse.war_sword": "Espada da Guerra",
    "item.apocalipse.famine_scythe": "Foice da Fome",
    "item.apocalipse.death_scythe": "Foice da Morte",
    "item.apocalipse.hell_king_blade": "Lamina do Rei do Inferno",
    "item.apocalipse.celestial_emperor_spear": "Lanca do Imperador Celestial",
    "item.apocalipse.fallen_sword": "Espada do Anjo Caido",
    "item.apocalipse.primordial_greatsword": "Montante Primordial",
    "item.apocalipse.void_scythe": "Foice do Vazio",
    "item.apocalipse.pestilence_bow": "Arco da Peste",
    "item.apocalipse.sacred_staff": "Cajado Sagrado",
    "item.apocalipse.infernal_staff": "Cajado Infernal",
    "item.apocalipse.apocalypse_staff": "Cajado do Apocalipse",
}
for ename, _, _, _, _ in ENTITIES_DEF:
    pretty = ename.replace("_", " ").title()
    LANG[f"entity.apocalipse.{ename}"] = pretty
    LANG[f"item.apocalipse.{ename}_spawn_egg"] = f"Invocar {pretty}"
for aset, _, _ in ARMOR_SETS:
    for p, pt in [("helmet","Capacete"),("chestplate","Peitoral"),("leggings","Calca"),("boots","Botas")]:
        LANG[f"item.apocalipse.{aset}_{p}"] = f"{pt} {aset.title()}"

write_json("src/main/resources/assets/apocalipse/lang/pt_br.json", LANG)
write_json("src/main/resources/assets/apocalipse/lang/en_us.json", LANG)

# 10 Sons OGG sintetizados
SOUNDS_DIR = "src/main/resources/assets/apocalipse/sounds"
os.makedirs(SOUNDS_DIR, exist_ok=True)
SOUND_SPECS = [
    ("apocalypse_horn", 2.2, 110.0, 82.0, True),
    ("boss_roar", 1.6, 95.0, 52.0, True),
    ("power_celestial", 0.9, 520.0, 880.0, False),
    ("power_demonic", 1.0, 180.0, 75.0, True),
    ("earthquake_rumble", 2.0, 62.0, 44.0, True),
    ("transformation_surge", 1.2, 220.0, 660.0, False),
    ("angel_chant", 1.4, 440.0, 554.0, False),
    ("demon_scream", 0.9, 320.0, 140.0, True),
    ("meteor_impact", 1.2, 130.0, 40.0, True),
    ("portal_open", 1.3, 280.0, 420.0, False),
]
sounds_json = {}
sr = 22050
for sname, dur, f0, f1, gritty in SOUND_SPECS:
    wav_p = f"/tmp/{sname}.wav"
    ogg_p = f"{SOUNDS_DIR}/{sname}.ogg"
    n = int(sr * dur)
    with wave.open(wav_p, "wb") as wf:
        wf.setnchannels(1); wf.setsampwidth(2); wf.setframerate(sr)
        frames = bytearray()
        for i in range(n):
            t = i / sr
            p = i / max(1, n)
            freq = f0 + (f1 - f0) * p
            env = min(1.0, p * 8.0) * min(1.0, (1.0 - p) * 3.5)
            val = math.sin(2 * math.pi * freq * t) * 0.65 + math.sin(2 * math.pi * freq * 1.5 * t) * 0.25
            if gritty:
                val += (((i * 1103515245 + 12345) >> 16) % 200 - 100) / 500.0
            sample = max(-32767, min(32767, int(val * env * 24000)))
            frames.extend(struct.pack("<h", sample))
        wf.writeframes(bytes(frames))
    subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-i", wav_p, "-c:a", "libvorbis", "-q:a", "3", ogg_p], check=True)
    sounds_json[sname] = {"sounds": [f"apocalipse:{sname}"]}

write_json("src/main/resources/assets/apocalipse/sounds.json", sounds_json)
print("mod_4_cliente_assets.py concluido com sucesso!")
