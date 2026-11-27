import os

def write_file(path, content):
    os.makedirs(os.path.dirname(path) or ".", exist_ok=True)
    with open(path, "w", encoding="utf-8", newline="\n") as f:
        f.write(content.lstrip("\n"))

write_file("src/main/java/com/apocalipse/power/PowerSystem.java", """
package com.apocalipse.power;

import com.apocalipse.capability.PlayerApocalypseData;
import com.apocalipse.config.ApocalypseConfig;
import com.apocalipse.entity.AngelEntity;
import com.apocalipse.entity.DemonEntity;
import com.apocalipse.entity.ModEntities;
import com.apocalipse.registry.ModSounds;
import net.minecraft.ChatFormatting;
import net.minecraft.core.BlockPos;
import net.minecraft.core.particles.ParticleTypes;
import net.minecraft.network.chat.Component;
import net.minecraft.server.level.ServerLevel;
import net.minecraft.server.level.ServerPlayer;
import net.minecraft.sounds.SoundEvents;
import net.minecraft.sounds.SoundSource;
import net.minecraft.world.effect.MobEffectInstance;
import net.minecraft.world.effect.MobEffects;
import net.minecraft.world.entity.EntityType;
import net.minecraft.world.entity.LightningBolt;
import net.minecraft.world.entity.LivingEntity;
import net.minecraft.world.entity.ai.attributes.AttributeInstance;
import net.minecraft.world.entity.ai.attributes.AttributeModifier;
import net.minecraft.world.entity.ai.attributes.Attributes;
import net.minecraft.world.entity.monster.Monster;
import net.minecraft.world.entity.projectile.SmallFireball;
import net.minecraft.world.phys.AABB;
import net.minecraft.world.phys.Vec3;

import java.util.List;
import java.util.UUID;

public class PowerSystem {
    private static final UUID MOD_HP = UUID.fromString("a1c07a00-1111-4000-8000-000000000001");
    private static final UUID MOD_DMG = UUID.fromString("a1c07a00-1111-4000-8000-000000000002");
    private static final UUID MOD_SPD = UUID.fromString("a1c07a00-1111-4000-8000-000000000003");
    private static final UUID MOD_ARM = UUID.fromString("a1c07a00-1111-4000-8000-000000000004");

    public static final String[] POWER_NAMES = {
            "Raio de Luz", "Cura Divina", "Escudo Celestial", "Explosao Sagrada",
            "Teleporte Celestial", "Invocar Anjo", "Julgamento Arcanjo", "Bencao Serafica",
            "Chama Infernal", "Energia Sombria", "Passo das Sombras", "Explosao Infernal",
            "Invocar Demonio", "Regen. Sobrenatural", "Chuva de Meteoros", "Ira Rei Demoniaco"
    };

    public static final int[] POWER_COSTS = {20, 24, 28, 42, 24, 52, 64, 72, 20, 28, 24, 44, 52, 32, 65, 78};
    public static final int[] POWER_REQ_LEVEL = {1, 1, 2, 4, 3, 5, 7, 9, 1, 1, 3, 4, 5, 2, 7, 9};

    public static final String[] TRANSFORM_NAMES = {
            "Humano", "Humano Corrompido", "Anjo", "Arcanjo", "Serafim",
            "Anjo Caido", "Demonio", "Demonio Superior", "Rei Demoniaco",
            "Guerreiro Celestial", "Entidade Apocaliptica"
    };

    public static final int[] TRANSFORM_REQ_LEVEL = {1, 1, 2, 5, 8, 4, 2, 5, 8, 6, 10};

    public static boolean isWingedTransformation(int t) {
        return t == 2 || t == 3 || t == 4 || t == 5 || t == 7 || t == 8 || t == 9 || t == 10;
    }

    public static void unlockPowerSkill(ServerPlayer player, PlayerApocalypseData data, int powerId) {
        if (powerId < 0 || powerId >= POWER_NAMES.length) return;
        if (data.isPowerUnlocked(powerId)) {
            selectPower(player, data, powerId);
            return;
        }
        if (!player.isCreative()) {
            if (data.level < POWER_REQ_LEVEL[powerId]) {
                player.displayClientMessage(Component.literal("Requer Nivel " + POWER_REQ_LEVEL[powerId] + " para desbloquear!").withStyle(ChatFormatting.RED), true);
                return;
            }
            if (data.skillPoints <= 0) {
                player.displayClientMessage(Component.literal("Sem Pontos de Habilidade! Suba de nivel derrotando criaturas.").withStyle(ChatFormatting.RED), true);
                return;
            }
            data.skillPoints--;
        }
        data.unlockPower(powerId);
        data.selectedPower = powerId;
        player.serverLevel().playSound(null, player.blockPosition(), SoundEvents.PLAYER_LEVELUP, SoundSource.PLAYERS, 0.9F, 1.3F);
        player.displayClientMessage(Component.literal("Habilidade desbloqueada: " + POWER_NAMES[powerId] + "!").withStyle(ChatFormatting.AQUA, ChatFormatting.BOLD), false);
    }

    public static void selectPower(ServerPlayer player, PlayerApocalypseData data, int powerId) {
        if (powerId < 0 || powerId >= POWER_NAMES.length) return;
        if (!data.isPowerUnlocked(powerId) && !player.isCreative()) {
            player.displayClientMessage(Component.literal("Desbloqueie na Arvore de Habilidades primeiro!").withStyle(ChatFormatting.YELLOW), true);
            return;
        }
        data.selectedPower = powerId;
        player.displayClientMessage(Component.literal("Poder equipado: " + POWER_NAMES[powerId]).withStyle(powerId < 8 ? ChatFormatting.GOLD : ChatFormatting.DARK_RED), true);
    }

    public static void toggleQuickTransformation(ServerPlayer player, PlayerApocalypseData data) {
        if (data.transformation != 0) {
            setTransformation(player, data, 0);
        } else {
            int pref = data.demonicRep > data.celestialRep ? (data.level >= 8 ? 8 : (data.level >= 5 ? 7 : 6))
                    : (data.level >= 8 ? 4 : (data.level >= 5 ? 3 : 2));
            if (data.level < TRANSFORM_REQ_LEVEL[pref] && !player.isCreative()) pref = 1;
            setTransformation(player, data, pref);
        }
    }

    public static void setTransformation(ServerPlayer player, PlayerApocalypseData data, int t) {
        if (t < 0 || t >= TRANSFORM_NAMES.length) return;
        if (t != 0 && data.level < TRANSFORM_REQ_LEVEL[t] && !player.isCreative()) {
            player.displayClientMessage(Component.literal("Requer Nivel Sobrenatural " + TRANSFORM_REQ_LEVEL[t] + "!").withStyle(ChatFormatting.RED), true);
            return;
        }
        data.transformation = t;
        applyTransformationAttributes(player, data);
        ServerLevel sl = player.serverLevel();
        sl.playSound(null, player.blockPosition(), ModSounds.TRANSFORMATION_SURGE.get(), SoundSource.PLAYERS, 1.0F, t == 0 ? 0.8F : 1.15F);
        var part = (t >= 5 && t <= 8) ? ParticleTypes.FLAME : (t == 10 ? ParticleTypes.DRAGON_BREATH : ParticleTypes.END_ROD);
        sl.sendParticles(part, player.getX(), player.getY() + 1.0, player.getZ(), 55, 0.8, 1.3, 0.8, 0.14);
        player.displayClientMessage(Component.literal("Transformacao ativa: " + TRANSFORM_NAMES[t]).withStyle(ChatFormatting.LIGHT_PURPLE, ChatFormatting.BOLD), false);
    }

    public static void applyTransformationAttributes(ServerPlayer player, PlayerApocalypseData data) {
        int t = data.transformation;
        double hp = 0, dmg = 0, spd = 0, arm = 0;
        switch (t) {
            case 1 -> { hp = 6; dmg = 2; spd = 0.02; arm = 2; }
            case 2 -> { hp = 12; dmg = 3; spd = 0.03; arm = 4; }
            case 3 -> { hp = 26; dmg = 7; spd = 0.05; arm = 9; }
            case 4 -> { hp = 40; dmg = 10; spd = 0.07; arm = 12; }
            case 5 -> { hp = 22; dmg = 8; spd = 0.05; arm = 7; }
            case 6 -> { hp = 14; dmg = 5; spd = 0.04; arm = 5; }
            case 7 -> { hp = 28; dmg = 8; spd = 0.05; arm = 8; }
            case 8 -> { hp = 42; dmg = 12; spd = 0.07; arm = 12; }
            case 9 -> { hp = 32; dmg = 9; spd = 0.05; arm = 14; }
            case 10 -> { hp = 56; dmg = 15; spd = 0.08; arm = 16; }
        }
        setMod(player.getAttribute(Attributes.MAX_HEALTH), MOD_HP, "apoc_hp", hp);
        setMod(player.getAttribute(Attributes.ATTACK_DAMAGE), MOD_DMG, "apoc_dmg", dmg);
        setMod(player.getAttribute(Attributes.MOVEMENT_SPEED), MOD_SPD, "apoc_spd", spd);
        setMod(player.getAttribute(Attributes.ARMOR), MOD_ARM, "apoc_arm", arm);

        if (player.getHealth() > player.getMaxHealth()) player.setHealth(player.getMaxHealth());
        if (!player.isCreative() && !player.isSpectator()) {
            boolean fly = isWingedTransformation(t);
            if (player.getAbilities().mayfly != fly) {
                player.getAbilities().mayfly = fly;
                if (!fly) player.getAbilities().flying = false;
                player.onUpdateAbilities();
            }
        }
    }

    private static void setMod(AttributeInstance inst, UUID id, String name, double val) {
        if (inst == null) return;
        inst.removeModifier(id);
        if (val != 0.0D) inst.addTransientModifier(new AttributeModifier(id, name, val, AttributeModifier.Operation.ADDITION));
    }

    public static void tickTransformationEffects(ServerPlayer player, PlayerApocalypseData data) {
        int t = data.transformation;
        if (t == 0) return;

        if (player.tickCount % 20 == 0) {
            if (t == 2 || t == 3 || t == 4 || t == 9) {
                player.addEffect(new MobEffectInstance(MobEffects.SLOW_FALLING, 60, 0, true, false));
                player.addEffect(new MobEffectInstance(MobEffects.REGENERATION, 60, (t == 4 ? 1 : 0), true, false));
            } else if (t == 6 || t == 7 || t == 8) {
                player.addEffect(new MobEffectInstance(MobEffects.FIRE_RESISTANCE, 80, 0, true, false));
                player.addEffect(new MobEffectInstance(MobEffects.NIGHT_VISION, 240, 0, true, false));
            } else if (t == 5 || t == 10) {
                player.addEffect(new MobEffectInstance(MobEffects.FIRE_RESISTANCE, 80, 0, true, false));
                player.addEffect(new MobEffectInstance(MobEffects.DAMAGE_RESISTANCE, 60, t == 10 ? 1 : 0, true, false));
            }
        }

        if (player.tickCount % 4 == 0 && isWingedTransformation(t)) {
            ServerLevel sl = player.serverLevel();
            double yaw = Math.toRadians(player.yBodyRot + 90.0D);
            double bx = -Math.cos(yaw) * 0.45D, bz = -Math.sin(yaw) * 0.45D;
            double sx = Math.sin(yaw), sz = -Math.cos(yaw);
            var p = (t == 2 || t == 3 || t == 4 || t == 9) ? ParticleTypes.END_ROD
                    : (t == 7 || t == 8 ? ParticleTypes.FLAME : (t == 10 ? ParticleTypes.DRAGON_BREATH : ParticleTypes.SOUL_FIRE_FLAME));
            int rows = (t == 4 || t == 10) ? 4 : 3;
            for (int i = 1; i <= rows; i++) {
                double spread = i * 0.42D;
                double lift = 0.85D + i * 0.25D + Math.sin(player.tickCount * 0.25D + i) * 0.12D;
                sl.sendParticles(p, player.getX() + bx + sx * spread, player.getY() + lift, player.getZ() + bz + sz * spread, 1, 0, 0, 0, 0);
                sl.sendParticles(p, player.getX() + bx - sx * spread, player.getY() + lift, player.getZ() + bz - sz * spread, 1, 0, 0, 0, 0);
            }
        }
    }

    public static void castPower(ServerPlayer player, PlayerApocalypseData data, int id) {
        if (id < 0 || id >= POWER_NAMES.length) return;
        if (!data.isPowerUnlocked(id) && !player.isCreative()) {
            player.displayClientMessage(Component.literal("Poder bloqueado! Desbloqueie na Arvore de Habilidades.").withStyle(ChatFormatting.RED), true);
            return;
        }
        if (data.cooldown > 0 && !player.isCreative()) {
            player.displayClientMessage(Component.literal("Recarregando (" + (data.cooldown / 20 + 1) + "s)").withStyle(ChatFormatting.YELLOW), true);
            return;
        }
        int cost = POWER_COSTS[id];
        if (data.energy < cost && !player.isCreative()) {
            player.displayClientMessage(Component.literal("Energia insuficiente! (" + cost + ")").withStyle(ChatFormatting.RED), true);
            return;
        }
        if (!player.isCreative()) {
            data.energy = Math.max(0.0F, data.energy - cost);
            data.cooldown = 32;
        }

        ServerLevel sl = player.serverLevel();
        Vec3 eye = player.getEyePosition();
        Vec3 look = player.getLookAngle();
        float mult = ApocalypseConfig.POWER_DAMAGE_MULTIPLIER.get().floatValue();
        float bonus = data.level * 1.4F;

        switch (id) {
            case 0 -> { // Raio de Luz
                sl.playSound(null, player.blockPosition(), ModSounds.POWER_CELESTIAL.get(), SoundSource.PLAYERS, 1.0F, 1.1F);
                LivingEntity hit = null;
                for (int s = 1; s <= 24; s++) {
                    Vec3 p = eye.add(look.scale(s));
                    sl.sendParticles(ParticleTypes.END_ROD, p.x, p.y, p.z, 3, 0.1, 0.1, 0.1, 0.02);
                    List<LivingEntity> list = sl.getEntitiesOfClass(LivingEntity.class, new AABB(p.x - 1, p.y - 1, p.z - 1, p.x + 1, p.y + 1, p.z + 1), e -> e != player && e.isAlive());
                    if (!list.isEmpty()) { hit = list.get(0); break; }
                }
                if (hit != null) {
                    float dmg = (12.0F + bonus + (hit instanceof DemonEntity ? 10.0F : 0)) * mult;
                    hit.hurt(sl.damageSources().indirectMagic(player, player), dmg);
                    LightningBolt bolt = EntityType.LIGHTNING_BOLT.create(sl);
                    if (bolt != null) { bolt.moveTo(hit.getX(), hit.getY(), hit.getZ()); sl.addFreshEntity(bolt); }
                }
                data.addCelestialRep(3); data.addCorruption(-2);
            }
            case 1 -> { // Cura Divina
                player.heal((9.0F + data.level) * mult);
                player.removeEffect(MobEffects.WITHER); player.removeEffect(MobEffects.POISON);
                player.removeEffect(MobEffects.BLINDNESS); player.removeEffect(MobEffects.WEAKNESS);
                data.addCorruption(-14); data.addCelestialRep(4);
                sl.playSound(null, player.blockPosition(), ModSounds.POWER_CELESTIAL.get(), SoundSource.PLAYERS, 1.0F, 1.3F);
                sl.sendParticles(ParticleTypes.HAPPY_VILLAGER, player.getX(), player.getY() + 1, player.getZ(), 32, 0.8, 1.0, 0.8, 0.05);
            }
            case 2 -> { // Escudo Celestial
                player.addEffect(new MobEffectInstance(MobEffects.ABSORPTION, 260, 2));
                player.addEffect(new MobEffectInstance(MobEffects.DAMAGE_RESISTANCE, 220, 1));
                for (LivingEntity e : sl.getEntitiesOfClass(LivingEntity.class, player.getBoundingBox().inflate(6.5), e -> e != player && e.isAlive())) {
                    Vec3 d = e.position().subtract(player.position()).normalize();
                    e.push(d.x * 1.5, 0.55, d.z * 1.5); e.hurtMarked = true;
                }
                sl.playSound(null, player.blockPosition(), ModSounds.POWER_CELESTIAL.get(), SoundSource.PLAYERS, 1.0F, 0.9F);
                sl.sendParticles(ParticleTypes.END_ROD, player.getX(), player.getY() + 1, player.getZ(), 50, 2.2, 1.0, 2.2, 0.1);
            }
            case 3 -> { // Explosao Sagrada
                for (LivingEntity e : sl.getEntitiesOfClass(LivingEntity.class, player.getBoundingBox().inflate(9.5), e -> e != player && !(e instanceof AngelEntity) && e.isAlive())) {
                    e.hurt(sl.damageSources().indirectMagic(player, player), (15.0F + bonus) * mult);
                    e.setSecondsOnFire(5);
                }
                sl.playSound(null, player.blockPosition(), SoundEvents.GENERIC_EXPLODE, SoundSource.PLAYERS, 1.0F, 1.4F);
                sl.sendParticles(ParticleTypes.FLASH, player.getX(), player.getY() + 1, player.getZ(), 4, 0.5, 0.5, 0.5, 0);
                sl.sendParticles(ParticleTypes.END_ROD, player.getX(), player.getY() + 1, player.getZ(), 75, 3.8, 1.5, 3.8, 0.2);
                data.addCelestialRep(5);
            }
            case 4 -> { // Teleporte Celestial
                Vec3 dst = eye.add(look.scale(15.0D));
                BlockPos bp = BlockPos.containing(dst);
                while (!sl.getBlockState(bp).isAir() && bp.getY() < 300) bp = bp.above();
                player.teleportTo(bp.getX() + 0.5, bp.getY(), bp.getZ() + 0.5);
                sl.playSound(null, bp, SoundEvents.ENDERMAN_TELEPORT, SoundSource.PLAYERS, 1.0F, 1.4F);
                sl.sendParticles(ParticleTypes.END_ROD, bp.getX() + 0.5, bp.getY() + 1, bp.getZ() + 0.5, 40, 0.6, 1.0, 0.6, 0.1);
            }
            case 5 -> { // Invocar Anjo
                AngelEntity a = (data.level >= 7 ? ModEntities.ARCHANGEL.get() : ModEntities.WARRIOR_ANGEL.get()).create(sl);
                if (a != null) {
                    a.moveTo(player.getX() + look.x * 2, player.getY(), player.getZ() + look.z * 2, player.getYRot(), 0);
                    sl.addFreshEntity(a);
                    sl.playSound(null, player.blockPosition(), ModSounds.ANGEL_CHANT.get(), SoundSource.PLAYERS, 1.0F, 1.0F);
                }
            }
            case 6 -> { // Julgamento de Arcanjo
                for (LivingEntity e : sl.getEntitiesOfClass(LivingEntity.class, player.getBoundingBox().inflate(13.0), en -> en instanceof Monster && en.isAlive())) {
                    e.hurt(sl.damageSources().indirectMagic(player, player), (20.0F + bonus) * mult);
                    LightningBolt bolt = EntityType.LIGHTNING_BOLT.create(sl);
                    if (bolt != null) { bolt.moveTo(e.getX(), e.getY(), e.getZ()); sl.addFreshEntity(bolt); }
                }
                sl.playSound(null, player.blockPosition(), ModSounds.POWER_CELESTIAL.get(), SoundSource.PLAYERS, 1.2F, 0.85F);
                data.addCelestialRep(10);
            }
            case 7 -> { // Bencao Serafica
                player.heal(player.getMaxHealth());
                player.addEffect(new MobEffectInstance(MobEffects.REGENERATION, 240, 2));
                player.addEffect(new MobEffectInstance(MobEffects.ABSORPTION, 300, 3));
                player.addEffect(new MobEffectInstance(MobEffects.MOVEMENT_SPEED, 240, 1));
                data.addCorruption(-30); data.addCelestialRep(12);
                sl.playSound(null, player.blockPosition(), ModSounds.ANGEL_CHANT.get(), SoundSource.PLAYERS, 1.2F, 1.1F);
                sl.sendParticles(ParticleTypes.END_ROD, player.getX(), player.getY() + 1, player.getZ(), 90, 3.0, 2.0, 3.0, 0.15);
            }
            case 8 -> { // Chama Infernal
                for (int i = -1; i <= 1; i++) {
                    Vec3 dir = look.yRot(i * 0.16F);
                    SmallFireball fb = new SmallFireball(sl, player, dir.x, dir.y, dir.z);
                    fb.setPos(eye.x + dir.x, eye.y - 0.1, eye.z + dir.z);
                    sl.addFreshEntity(fb);
                }
                data.addCorruption(3); data.addDemonicRep(3);
                sl.playSound(null, player.blockPosition(), ModSounds.POWER_DEMONIC.get(), SoundSource.PLAYERS, 1.0F, 1.0F);
            }
            case 9 -> { // Energia Sombria
                float healed = 0;
                for (LivingEntity e : sl.getEntitiesOfClass(LivingEntity.class, player.getBoundingBox().inflate(8.5), en -> en != player && en.isAlive())) {
                    e.hurt(sl.damageSources().wither(), (11.0F + bonus) * mult);
                    e.addEffect(new MobEffectInstance(MobEffects.WITHER, 100, 1));
                    healed += 2.5F;
                }
                if (healed > 0) player.heal(Math.min(14.0F, healed));
                data.addCorruption(4); data.addDemonicRep(4);
                sl.playSound(null, player.blockPosition(), ModSounds.POWER_DEMONIC.get(), SoundSource.PLAYERS, 1.0F, 0.7F);
                sl.sendParticles(ParticleTypes.SOUL_FIRE_FLAME, player.getX(), player.getY() + 1, player.getZ(), 60, 3.0, 1.0, 3.0, 0.1);
            }
            case 10 -> { // Passo das Sombras
                Vec3 dst = eye.add(look.scale(13.0D));
                BlockPos bp = BlockPos.containing(dst);
                while (!sl.getBlockState(bp).isAir() && bp.getY() < 300) bp = bp.above();
                player.teleportTo(bp.getX() + 0.5, bp.getY(), bp.getZ() + 0.5);
                player.addEffect(new MobEffectInstance(MobEffects.INVISIBILITY, 110, 0));
                player.addEffect(new MobEffectInstance(MobEffects.MOVEMENT_SPEED, 110, 1));
                data.addCorruption(3);
                sl.playSound(null, bp, SoundEvents.ENDERMAN_TELEPORT, SoundSource.PLAYERS, 1.0F, 0.6F);
                sl.sendParticles(ParticleTypes.LARGE_SMOKE, bp.getX() + 0.5, bp.getY() + 1, bp.getZ() + 0.5, 40, 0.6, 1.0, 0.6, 0.08);
            }
            case 11 -> { // Explosao Infernal
                for (LivingEntity e : sl.getEntitiesOfClass(LivingEntity.class, player.getBoundingBox().inflate(9.5), en -> en != player && en.isAlive())) {
                    e.hurt(sl.damageSources().onFire(), (16.0F + bonus) * mult);
                    e.setSecondsOnFire(8);
                }
                data.addCorruption(6); data.addDemonicRep(5);
                sl.playSound(null, player.blockPosition(), SoundEvents.GENERIC_EXPLODE, SoundSource.PLAYERS, 1.0F, 0.7F);
                sl.sendParticles(ParticleTypes.FLAME, player.getX(), player.getY() + 1, player.getZ(), 85, 3.8, 1.2, 3.8, 0.2);
            }
            case 12 -> { // Invocar Demonio
                DemonEntity d = (data.level >= 7 ? ModEntities.DEMON_GENERAL.get() : ModEntities.SHADOW_DEMON.get()).create(sl);
                if (d != null) {
                    d.moveTo(player.getX() + look.x * 3, player.getY(), player.getZ() + look.z * 3, player.getYRot(), 0);
                    sl.addFreshEntity(d);
                    data.addCorruption(7); data.addDemonicRep(5);
                    sl.playSound(null, player.blockPosition(), ModSounds.DEMON_SCREAM.get(), SoundSource.PLAYERS, 1.0F, 0.85F);
                }
            }
            case 13 -> { // Regeneracao Sobrenatural
                player.addEffect(new MobEffectInstance(MobEffects.REGENERATION, 220, 2));
                player.addEffect(new MobEffectInstance(MobEffects.DAMAGE_BOOST, 220, 1));
                player.addEffect(new MobEffectInstance(MobEffects.FIRE_RESISTANCE, 280, 0));
                data.addCorruption(5);
                sl.playSound(null, player.blockPosition(), ModSounds.POWER_DEMONIC.get(), SoundSource.PLAYERS, 1.0F, 0.9F);
                sl.sendParticles(ParticleTypes.CRIMSON_SPORE, player.getX(), player.getY() + 1, player.getZ(), 45, 1.2, 1.0, 1.2, 0.1);
            }
            case 14 -> { // Chuva de Meteoros Infernal
                Vec3 center = eye.add(look.scale(10.0D));
                for (int i = 0; i < 6; i++) {
                    double ox = (sl.random.nextDouble() - 0.5) * 10.0;
                    double oz = (sl.random.nextDouble() - 0.5) * 10.0;
                    SmallFireball fb = new SmallFireball(sl, center.x + ox, center.y + 18.0, center.z + oz, 0, -1.1, 0);
                    sl.addFreshEntity(fb);
                }
                sl.playSound(null, player.blockPosition(), ModSounds.METEOR_IMPACT.get(), SoundSource.PLAYERS, 1.2F, 0.8F);
                data.addCorruption(8); data.addDemonicRep(8);
            }
            case 15 -> { // Ira do Rei Demoniaco
                for (LivingEntity e : sl.getEntitiesOfClass(LivingEntity.class, player.getBoundingBox().inflate(13.0), en -> en != player && en.isAlive())) {
                    e.hurt(sl.damageSources().onFire(), (24.0F + bonus) * mult);
                    e.setSecondsOnFire(12);
                    e.addEffect(new MobEffectInstance(MobEffects.WITHER, 140, 2));
                    Vec3 d = e.position().subtract(player.position()).normalize();
                    e.push(d.x * 1.4, 0.65, d.z * 1.4); e.hurtMarked = true;
                }
                player.addEffect(new MobEffectInstance(MobEffects.DAMAGE_BOOST, 240, 2));
                data.addCorruption(12); data.addDemonicRep(14);
                sl.playSound(null, player.blockPosition(), ModSounds.BOSS_ROAR.get(), SoundSource.PLAYERS, 1.3F, 0.85F);
                sl.sendParticles(ParticleTypes.LAVA, player.getX(), player.getY() + 1, player.getZ(), 80, 4.5, 1.5, 4.5, 0.15);
            }
        }
    }
}
""")

write_file("src/main/java/com/apocalipse/registry/ModBlocks.java", """
package com.apocalipse.registry;

import com.apocalipse.ApocalipseMod;
import com.apocalipse.entity.ApocalypseBossEntity;
import com.apocalipse.world.ModDimensions;
import net.minecraft.ChatFormatting;
import net.minecraft.core.BlockPos;
import net.minecraft.core.particles.ParticleTypes;
import net.minecraft.network.chat.Component;
import net.minecraft.resources.ResourceKey;
import net.minecraft.server.level.ServerLevel;
import net.minecraft.server.level.ServerPlayer;
import net.minecraft.world.InteractionHand;
import net.minecraft.world.InteractionResult;
import net.minecraft.world.effect.MobEffectInstance;
import net.minecraft.world.effect.MobEffects;
import net.minecraft.world.entity.Entity;
import net.minecraft.world.entity.player.Player;
import net.minecraft.world.item.BlockItem;
import net.minecraft.world.item.Item;
import net.minecraft.world.item.ItemStack;
import net.minecraft.world.level.Level;
import net.minecraft.world.level.block.Block;
import net.minecraft.world.level.block.SoundType;
import net.minecraft.world.level.block.state.BlockBehaviour;
import net.minecraft.world.level.block.state.BlockState;
import net.minecraft.world.level.material.MapColor;
import net.minecraft.world.phys.BlockHitResult;
import net.minecraftforge.registries.DeferredRegister;
import net.minecraftforge.registries.ForgeRegistries;
import net.minecraftforge.registries.RegistryObject;

import java.util.function.Supplier;

public class ModBlocks {
    public static final DeferredRegister<Block> BLOCKS =
            DeferredRegister.create(ForgeRegistries.BLOCKS, ApocalipseMod.MOD_ID);

    public static final RegistryObject<Block> CELESTIAL_ORE = register("celestial_ore",
            () -> new Block(BlockBehaviour.Properties.of().mapColor(MapColor.GOLD).strength(4.0F, 8.0F).requiresCorrectToolForDrops().lightLevel(s -> 7).sound(SoundType.STONE)));
    public static final RegistryObject<Block> INFERNAL_ORE = register("infernal_ore",
            () -> new Block(BlockBehaviour.Properties.of().mapColor(MapColor.NETHER).strength(4.0F, 8.0F).requiresCorrectToolForDrops().lightLevel(s -> 6).sound(SoundType.NETHER_ORE)));
    public static final RegistryObject<Block> APOCALYPSE_CRYSTAL_ORE = register("apocalypse_crystal_ore",
            () -> new Block(BlockBehaviour.Properties.of().mapColor(MapColor.COLOR_PURPLE).strength(5.0F, 10.0F).requiresCorrectToolForDrops().lightLevel(s -> 9).sound(SoundType.AMETHYST)));

    public static final RegistryObject<Block> SACRED_STONE = register("sacred_stone",
            () -> new Block(BlockBehaviour.Properties.of().mapColor(MapColor.QUARTZ).strength(3.0F, 8.0F).lightLevel(s -> 4).sound(SoundType.STONE)));
    public static final RegistryObject<Block> INFERNAL_STONE = register("infernal_stone",
            () -> new Block(BlockBehaviour.Properties.of().mapColor(MapColor.CRIMSON_NYLIUM).strength(3.5F, 9.0F).sound(SoundType.BASALT)));
    public static final RegistryObject<Block> CORRUPTED_EARTH = register("corrupted_earth",
            () -> new Block(BlockBehaviour.Properties.of().mapColor(MapColor.COLOR_BLACK).strength(1.5F, 3.0F).sound(SoundType.SOUL_SOIL)));
    public static final RegistryObject<Block> APOCALYPSE_BRICK = register("apocalypse_brick",
            () -> new Block(BlockBehaviour.Properties.of().mapColor(MapColor.COLOR_RED).strength(4.0F, 12.0F).sound(SoundType.DEEPSLATE_BRICKS)));

    public static final RegistryObject<Block> SUMMONING_ALTAR = register("summoning_altar",
            () -> new SummoningAltarBlock(BlockBehaviour.Properties.of().mapColor(MapColor.COLOR_BLACK).strength(6.0F, 24.0F).lightLevel(s -> 11).sound(SoundType.STONE)));
    public static final RegistryObject<Block> SURVIVOR_BEACON = register("survivor_beacon",
            () -> new SurvivorBeaconBlock(BlockBehaviour.Properties.of().mapColor(MapColor.DIAMOND).strength(4.0F, 12.0F).lightLevel(s -> 15).sound(SoundType.GLASS)));

    public static final RegistryObject<Block> CELESTIAL_PORTAL_BLOCK = register("celestial_portal_block",
            () -> new DimensionalPortalBlock(ModDimensions.CELESTIAL, BlockBehaviour.Properties.of().mapColor(MapColor.GOLD).strength(4.0F).noCollission().lightLevel(s -> 15).sound(SoundType.GLASS)));
    public static final RegistryObject<Block> INFERNAL_PORTAL_BLOCK = register("infernal_portal_block",
            () -> new DimensionalPortalBlock(ModDimensions.INFERNAL, BlockBehaviour.Properties.of().mapColor(MapColor.FIRE).strength(4.0F).noCollission().lightLevel(s -> 15).sound(SoundType.GLASS)));
    public static final RegistryObject<Block> APOCALYPSE_PORTAL_BLOCK = register("apocalypse_portal_block",
            () -> new DimensionalPortalBlock(ModDimensions.APOCALYPSE, BlockBehaviour.Properties.of().mapColor(MapColor.COLOR_PURPLE).strength(4.0F).noCollission().lightLevel(s -> 15).sound(SoundType.GLASS)));

    private static <T extends Block> RegistryObject<T> register(String name, Supplier<T> sup) {
        RegistryObject<T> reg = BLOCKS.register(name, sup);
        ModItems.ITEMS.register(name, () -> new BlockItem(reg.get(), new Item.Properties()));
        return reg;
    }

    public static class SummoningAltarBlock extends Block {
        public SummoningAltarBlock(Properties props) { super(props); }

        @Override
        public InteractionResult use(BlockState state, Level level, BlockPos pos, Player player, InteractionHand hand, BlockHitResult hit) {
            ItemStack st = player.getItemInHand(hand);
            if (!level.isClientSide && level instanceof ServerLevel sl) {
                ApocalypseBossEntity.Kind kind = null;
                if (st.is(ModItems.WAR_SEAL.get())) kind = ApocalypseBossEntity.Kind.WAR;
                else if (st.is(ModItems.PESTILENCE_SEAL.get())) kind = ApocalypseBossEntity.Kind.PESTILENCE;
                else if (st.is(ModItems.FAMINE_SEAL.get())) kind = ApocalypseBossEntity.Kind.FAMINE;
                else if (st.is(ModItems.DEATH_SEAL.get())) kind = ApocalypseBossEntity.Kind.DEATH;
                else if (st.is(ModItems.HELL_KING_SEAL.get())) kind = ApocalypseBossEntity.Kind.HELL_KING;
                else if (st.is(ModItems.CELESTIAL_EMPEROR_SEAL.get())) kind = ApocalypseBossEntity.Kind.CELESTIAL_EMPEROR;
                else if (st.is(ModItems.SUPREME_FALLEN_SEAL.get())) kind = ApocalypseBossEntity.Kind.SUPREME_FALLEN_ANGEL;
                else if (st.is(ModItems.PRIMORDIAL_DEMON_SEAL.get())) kind = ApocalypseBossEntity.Kind.PRIMORDIAL_DEMON;
                else if (st.is(ModItems.WORLD_DEVOURER_SEAL.get())) kind = ApocalypseBossEntity.Kind.WORLD_DEVOURER;
                else if (st.is(ModItems.VOID_ENTITY_SEAL.get())) kind = ApocalypseBossEntity.Kind.VOID_ENTITY;
                else if (st.is(ModItems.APOCALYPSE_HERALD_SEAL.get())) kind = ApocalypseBossEntity.Kind.APOCALYPSE_HERALD;

                if (kind != null) {
                    if (!player.isCreative()) st.shrink(1);
                    ApocalypseBossEntity.spawnBossWithRitual(sl, pos.above(), kind);
                    return InteractionResult.SUCCESS;
                }
                player.displayClientMessage(Component.literal("Use qualquer Selo de Chefe neste Altar para invocar o chefao!").withStyle(ChatFormatting.GOLD), false);
            }
            return InteractionResult.sidedSuccess(level.isClientSide);
        }
    }

    public static class SurvivorBeaconBlock extends Block {
        public SurvivorBeaconBlock(Properties props) { super(props); }

        @Override
        public InteractionResult use(BlockState state, Level level, BlockPos pos, Player player, InteractionHand hand, BlockHitResult hit) {
            if (!level.isClientSide && level instanceof ServerLevel sl) {
                player.heal(player.getMaxHealth());
                player.removeEffect(MobEffects.WITHER);
                player.removeEffect(MobEffects.POISON);
                player.addEffect(new MobEffectInstance(MobEffects.DAMAGE_RESISTANCE, 300, 1));
                player.addEffect(new MobEffectInstance(MobEffects.REGENERATION, 200, 1));
                sl.sendParticles(ParticleTypes.END_ROD, pos.getX() + 0.5, pos.getY() + 1.5, pos.getZ() + 0.5, 35, 0.8, 1.0, 0.8, 0.08);
                player.displayClientMessage(Component.literal("Farol dos Sobreviventes restaurou sua vida e concedeu protecao!").withStyle(ChatFormatting.AQUA), true);
            }
            return InteractionResult.sidedSuccess(level.isClientSide);
        }
    }

    public static class DimensionalPortalBlock extends Block {
        private final ResourceKey<Level> targetDim;
        public DimensionalPortalBlock(ResourceKey<Level> targetDim, Properties props) { super(props); this.targetDim = targetDim; }

        @Override
        public InteractionResult use(BlockState state, Level level, BlockPos pos, Player player, InteractionHand hand, BlockHitResult hit) {
            if (!level.isClientSide && player instanceof ServerPlayer sp) ModDimensions.teleportPlayer(sp, targetDim);
            return InteractionResult.sidedSuccess(level.isClientSide);
        }

        @Override
        public void entityInside(BlockState state, Level level, BlockPos pos, Entity entity) {
            if (!level.isClientSide && entity instanceof ServerPlayer sp) {
                if (level.getGameTime() >= sp.getPersistentData().getLong("apoc_portal_cd")) {
                    ModDimensions.teleportPlayer(sp, targetDim);
                }
            }
        }
    }
}
""")

write_file("src/main/java/com/apocalipse/registry/ModItems.java", """
package com.apocalipse.registry;

import com.apocalipse.ApocalipseMod;
import com.apocalipse.capability.PlayerDataProvider;
import com.apocalipse.client.ClientHooks;
import com.apocalipse.entity.ApocalypseBossEntity;
import com.apocalipse.entity.DemonEntity;
import com.apocalipse.entity.ModEntities;
import com.apocalipse.network.ModNetwork;
import com.apocalipse.world.ApocalypseSavedData;
import com.apocalipse.world.ModDimensions;
import net.minecraft.ChatFormatting;
import net.minecraft.core.BlockPos;
import net.minecraft.core.particles.ParticleTypes;
import net.minecraft.core.registries.Registries;
import net.minecraft.network.chat.Component;
import net.minecraft.resources.ResourceKey;
import net.minecraft.server.level.ServerLevel;
import net.minecraft.server.level.ServerPlayer;
import net.minecraft.sounds.SoundEvent;
import net.minecraft.sounds.SoundEvents;
import net.minecraft.sounds.SoundSource;
import net.minecraft.world.InteractionHand;
import net.minecraft.world.InteractionResultHolder;
import net.minecraft.world.effect.MobEffectInstance;
import net.minecraft.world.effect.MobEffects;
import net.minecraft.world.entity.EntityType;
import net.minecraft.world.entity.LightningBolt;
import net.minecraft.world.entity.LivingEntity;
import net.minecraft.world.entity.player.Player;
import net.minecraft.world.entity.projectile.AbstractArrow;
import net.minecraft.world.entity.projectile.Arrow;
import net.minecraft.world.entity.projectile.SmallFireball;
import net.minecraft.world.item.*;
import net.minecraft.world.item.crafting.Ingredient;
import net.minecraft.world.level.Level;
import net.minecraft.world.phys.Vec3;
import net.minecraftforge.api.distmarker.Dist;
import net.minecraftforge.common.ForgeSpawnEggItem;
import net.minecraftforge.fml.DistExecutor;
import net.minecraftforge.registries.DeferredRegister;
import net.minecraftforge.registries.ForgeRegistries;
import net.minecraftforge.registries.RegistryObject;

import java.util.function.Supplier;

public class ModItems {
    public static final DeferredRegister<Item> ITEMS = DeferredRegister.create(ForgeRegistries.ITEMS, ApocalipseMod.MOD_ID);
    public static final DeferredRegister<CreativeModeTab> TABS = DeferredRegister.create(Registries.CREATIVE_MODE_TAB, ApocalipseMod.MOD_ID);

    // Materiais, Reliquias e Pocoes Especiais
    public static final RegistryObject<Item> CELESTIAL_INGOT = ITEMS.register("celestial_ingot", () -> new Item(new Item.Properties().rarity(Rarity.RARE)));
    public static final RegistryObject<Item> INFERNAL_INGOT = ITEMS.register("infernal_ingot", () -> new Item(new Item.Properties().rarity(Rarity.RARE).fireResistant()));
    public static final RegistryObject<Item> APOCALYPSE_CRYSTAL = ITEMS.register("apocalypse_crystal", () -> new Item(new Item.Properties().rarity(Rarity.EPIC).fireResistant()));
    public static final RegistryObject<Item> CELESTIAL_FRAGMENT = ITEMS.register("celestial_fragment", () -> new Item(new Item.Properties().rarity(Rarity.UNCOMMON)));
    public static final RegistryObject<Item> INFERNAL_ESSENCE = ITEMS.register("infernal_essence", () -> new Item(new Item.Properties().rarity(Rarity.UNCOMMON).fireResistant()));

    public static final RegistryObject<Item> DIVINE_RELIC = ITEMS.register("divine_relic", () -> new RelicItem(0, new Item.Properties().stacksTo(16).rarity(Rarity.EPIC)));
    public static final RegistryObject<Item> CURSED_ARTIFACT = ITEMS.register("cursed_artifact", () -> new RelicItem(1, new Item.Properties().stacksTo(16).rarity(Rarity.EPIC).fireResistant()));
    public static final RegistryObject<Item> WORLD_DEVOURER_RELIC = ITEMS.register("world_devourer_relic", () -> new RelicItem(2, new Item.Properties().stacksTo(16).rarity(Rarity.EPIC).fireResistant()));
    public static final RegistryObject<Item> ELIXIR_PURIFICATION = ITEMS.register("elixir_purification", () -> new RelicItem(3, new Item.Properties().stacksTo(16).rarity(Rarity.RARE)));
    public static final RegistryObject<Item> ELIXIR_CHAOS = ITEMS.register("elixir_chaos", () -> new RelicItem(4, new Item.Properties().stacksTo(16).rarity(Rarity.RARE).fireResistant()));

    // Grimorio, Selo Mundial e 11 Selos de Chefes
    public static final RegistryObject<Item> APOCALYPSE_GRIMOIRE = ITEMS.register("apocalypse_grimoire", () -> new GrimoireItem(new Item.Properties().stacksTo(1).rarity(Rarity.EPIC)));
    public static final RegistryObject<Item> APOCALYPSE_SEAL = ITEMS.register("apocalypse_seal", () -> new ApocalypseSealItem(new Item.Properties().stacksTo(16).rarity(Rarity.EPIC)));
    public static final RegistryObject<Item> WAR_SEAL = ITEMS.register("war_seal", () -> new BossSealItem(ApocalypseBossEntity.Kind.WAR));
    public static final RegistryObject<Item> PESTILENCE_SEAL = ITEMS.register("pestilence_seal", () -> new BossSealItem(ApocalypseBossEntity.Kind.PESTILENCE));
    public static final RegistryObject<Item> FAMINE_SEAL = ITEMS.register("famine_seal", () -> new BossSealItem(ApocalypseBossEntity.Kind.FAMINE));
    public static final RegistryObject<Item> DEATH_SEAL = ITEMS.register("death_seal", () -> new BossSealItem(ApocalypseBossEntity.Kind.DEATH));
    public static final RegistryObject<Item> HELL_KING_SEAL = ITEMS.register("hell_king_seal", () -> new BossSealItem(ApocalypseBossEntity.Kind.HELL_KING));
    public static final RegistryObject<Item> CELESTIAL_EMPEROR_SEAL = ITEMS.register("celestial_emperor_seal", () -> new BossSealItem(ApocalypseBossEntity.Kind.CELESTIAL_EMPEROR));
    public static final RegistryObject<Item> SUPREME_FALLEN_SEAL = ITEMS.register("supreme_fallen_seal", () -> new BossSealItem(ApocalypseBossEntity.Kind.SUPREME_FALLEN_ANGEL));
    public static final RegistryObject<Item> PRIMORDIAL_DEMON_SEAL = ITEMS.register("primordial_demon_seal", () -> new BossSealItem(ApocalypseBossEntity.Kind.PRIMORDIAL_DEMON));
    public static final RegistryObject<Item> WORLD_DEVOURER_SEAL = ITEMS.register("world_devourer_seal", () -> new BossSealItem(ApocalypseBossEntity.Kind.WORLD_DEVOURER));
    public static final RegistryObject<Item> VOID_ENTITY_SEAL = ITEMS.register("void_entity_seal", () -> new BossSealItem(ApocalypseBossEntity.Kind.VOID_ENTITY));
    public static final RegistryObject<Item> APOCALYPSE_HERALD_SEAL = ITEMS.register("apocalypse_herald_seal", () -> new BossSealItem(ApocalypseBossEntity.Kind.APOCALYPSE_HERALD));

    // Chaves Dimensionais
    public static final RegistryObject<Item> CELESTIAL_KEY = ITEMS.register("celestial_key", () -> new DimensionKeyItem(ModDimensions.CELESTIAL));
    public static final RegistryObject<Item> INFERNAL_KEY = ITEMS.register("infernal_key", () -> new DimensionKeyItem(ModDimensions.INFERNAL));
    public static final RegistryObject<Item> APOCALYPSE_KEY = ITEMS.register("apocalypse_key", () -> new DimensionKeyItem(ModDimensions.APOCALYPSE));

    // 16 Armas Unicas
    public static final RegistryObject<Item> ANGELIC_SWORD = ITEMS.register("angelic_sword", () -> new ApocalypseWeaponItem(ModTier.CELESTIAL, 5, -2.2F, 0));
    public static final RegistryObject<Item> DEMONIC_SWORD = ITEMS.register("demonic_sword", () -> new ApocalypseWeaponItem(ModTier.DEMONIC, 6, -2.3F, 1));
    public static final RegistryObject<Item> CELESTIAL_SPEAR = ITEMS.register("celestial_spear", () -> new ApocalypseWeaponItem(ModTier.CELESTIAL, 6, -2.0F, 0));
    public static final RegistryObject<Item> DEMONIC_SCYTHE = ITEMS.register("demonic_scythe", () -> new ApocalypseWeaponItem(ModTier.DEMONIC, 7, -2.3F, 1));
    public static final RegistryObject<Item> WAR_SWORD = ITEMS.register("war_sword", () -> new ApocalypseWeaponItem(ModTier.HORSEMAN, 9, -2.2F, 2));
    public static final RegistryObject<Item> FAMINE_SCYTHE = ITEMS.register("famine_scythe", () -> new ApocalypseWeaponItem(ModTier.HORSEMAN, 8, -2.1F, 3));
    public static final RegistryObject<Item> DEATH_SCYTHE = ITEMS.register("death_scythe", () -> new ApocalypseWeaponItem(ModTier.HORSEMAN, 10, -2.3F, 4));
    public static final RegistryObject<Item> HELL_KING_BLADE = ITEMS.register("hell_king_blade", () -> new ApocalypseWeaponItem(ModTier.SUPREME, 13, -2.2F, 5));
    public static final RegistryObject<Item> CELESTIAL_EMPEROR_SPEAR = ITEMS.register("celestial_emperor_spear", () -> new ApocalypseWeaponItem(ModTier.SUPREME, 12, -2.0F, 6));
    public static final RegistryObject<Item> FALLEN_SWORD = ITEMS.register("fallen_sword", () -> new ApocalypseWeaponItem(ModTier.SUPREME, 11, -2.1F, 7));
    public static final RegistryObject<Item> PRIMORDIAL_GREATSWORD = ITEMS.register("primordial_greatsword", () -> new ApocalypseWeaponItem(ModTier.SUPREME, 15, -2.5F, 5));
    public static final RegistryObject<Item> VOID_SCYTHE = ITEMS.register("void_scythe", () -> new ApocalypseWeaponItem(ModTier.SUPREME, 12, -2.1F, 8));
    public static final RegistryObject<Item> PESTILENCE_BOW = ITEMS.register("pestilence_bow", () -> new PestilenceBowItem(new Item.Properties().durability(1000).rarity(Rarity.EPIC)));
    public static final RegistryObject<Item> SACRED_STAFF = ITEMS.register("sacred_staff", () -> new MagicStaffItem(0, new Item.Properties().durability(700).rarity(Rarity.RARE)));
    public static final RegistryObject<Item> INFERNAL_STAFF = ITEMS.register("infernal_staff", () -> new MagicStaffItem(1, new Item.Properties().durability(700).rarity(Rarity.RARE).fireResistant()));
    public static final RegistryObject<Item> APOCALYPSE_STAFF = ITEMS.register("apocalypse_staff", () -> new MagicStaffItem(2, new Item.Properties().durability(1400).rarity(Rarity.EPIC).fireResistant()));

    // 5 Conjuntos Completos de Armaduras
    public static final RegistryObject<Item> ANGELIC_HELMET = regArmor("angelic_helmet", ModArmorMaterial.ANGELIC, ArmorItem.Type.HELMET);
    public static final RegistryObject<Item> ANGELIC_CHESTPLATE = regArmor("angelic_chestplate", ModArmorMaterial.ANGELIC, ArmorItem.Type.CHESTPLATE);
    public static final RegistryObject<Item> ANGELIC_LEGGINGS = regArmor("angelic_leggings", ModArmorMaterial.ANGELIC, ArmorItem.Type.LEGGINGS);
    public static final RegistryObject<Item> ANGELIC_BOOTS = regArmor("angelic_boots", ModArmorMaterial.ANGELIC, ArmorItem.Type.BOOTS);

    public static final RegistryObject<Item> DEMONIC_HELMET = regArmor("demonic_helmet", ModArmorMaterial.DEMONIC, ArmorItem.Type.HELMET);
    public static final RegistryObject<Item> DEMONIC_CHESTPLATE = regArmor("demonic_chestplate", ModArmorMaterial.DEMONIC, ArmorItem.Type.CHESTPLATE);
    public static final RegistryObject<Item> DEMONIC_LEGGINGS = regArmor("demonic_leggings", ModArmorMaterial.DEMONIC, ArmorItem.Type.LEGGINGS);
    public static final RegistryObject<Item> DEMONIC_BOOTS = regArmor("demonic_boots", ModArmorMaterial.DEMONIC, ArmorItem.Type.BOOTS);

    public static final RegistryObject<Item> ARCHANGEL_HELMET = regArmor("archangel_helmet", ModArmorMaterial.ARCHANGEL, ArmorItem.Type.HELMET);
    public static final RegistryObject<Item> ARCHANGEL_CHESTPLATE = regArmor("archangel_chestplate", ModArmorMaterial.ARCHANGEL, ArmorItem.Type.CHESTPLATE);
    public static final RegistryObject<Item> ARCHANGEL_LEGGINGS = regArmor("archangel_leggings", ModArmorMaterial.ARCHANGEL, ArmorItem.Type.LEGGINGS);
    public static final RegistryObject<Item> ARCHANGEL_BOOTS = regArmor("archangel_boots", ModArmorMaterial.ARCHANGEL, ArmorItem.Type.BOOTS);

    public static final RegistryObject<Item> FALLEN_HELMET = regArmor("fallen_helmet", ModArmorMaterial.FALLEN, ArmorItem.Type.HELMET);
    public static final RegistryObject<Item> FALLEN_CHESTPLATE = regArmor("fallen_chestplate", ModArmorMaterial.FALLEN, ArmorItem.Type.CHESTPLATE);
    public static final RegistryObject<Item> FALLEN_LEGGINGS = regArmor("fallen_leggings", ModArmorMaterial.FALLEN, ArmorItem.Type.LEGGINGS);
    public static final RegistryObject<Item> FALLEN_BOOTS = regArmor("fallen_boots", ModArmorMaterial.FALLEN, ArmorItem.Type.BOOTS);

    public static final RegistryObject<Item> HORSEMAN_HELMET = regArmor("horseman_helmet", ModArmorMaterial.HORSEMAN, ArmorItem.Type.HELMET);
    public static final RegistryObject<Item> HORSEMAN_CHESTPLATE = regArmor("horseman_chestplate", ModArmorMaterial.HORSEMAN, ArmorItem.Type.CHESTPLATE);
    public static final RegistryObject<Item> HORSEMAN_LEGGINGS = regArmor("horseman_leggings", ModArmorMaterial.HORSEMAN, ArmorItem.Type.LEGGINGS);
    public static final RegistryObject<Item> HORSEMAN_BOOTS = regArmor("horseman_boots", ModArmorMaterial.HORSEMAN, ArmorItem.Type.BOOTS);

    // 31 Ovos de Invocacao
    public static final RegistryObject<Item> LESSER_DEMON_EGG = regEgg("lesser_demon_spawn_egg", ModEntities.LESSER_DEMON, 0x5A0A0A, 0xFF4500);
    public static final RegistryObject<Item> GIANT_DEMON_EGG = regEgg("giant_demon_spawn_egg", ModEntities.GIANT_DEMON, 0x3A0505, 0xFF8C00);
    public static final RegistryObject<Item> FLYING_DEMON_EGG = regEgg("flying_demon_spawn_egg", ModEntities.FLYING_DEMON, 0x4A0E1E, 0xFF3366);
    public static final RegistryObject<Item> FIRE_DEMON_EGG = regEgg("fire_demon_spawn_egg", ModEntities.FIRE_DEMON, 0x8B1A00, 0xFFD700);
    public static final RegistryObject<Item> SHADOW_DEMON_EGG = regEgg("shadow_demon_spawn_egg", ModEntities.SHADOW_DEMON, 0x12081A, 0x9B30FF);
    public static final RegistryObject<Item> INVISIBLE_DEMON_EGG = regEgg("invisible_demon_spawn_egg", ModEntities.INVISIBLE_DEMON, 0x222233, 0xAAAAFF);
    public static final RegistryObject<Item> DEMON_GENERAL_EGG = regEgg("demon_general_spawn_egg", ModEntities.DEMON_GENERAL, 0x2E0000, 0xD4AF37);
    public static final RegistryObject<Item> HELL_PRINCE_EGG = regEgg("hell_prince_spawn_egg", ModEntities.HELL_PRINCE, 0x440022, 0xFF5500);

    public static final RegistryObject<Item> COMMON_ANGEL_EGG = regEgg("common_angel_spawn_egg", ModEntities.COMMON_ANGEL, 0xF8F8FF, 0xFFEE88);
    public static final RegistryObject<Item> WARRIOR_ANGEL_EGG = regEgg("warrior_angel_spawn_egg", ModEntities.WARRIOR_ANGEL, 0xE6F2FF, 0xFFD700);
    public static final RegistryObject<Item> ARCHANGEL_EGG = regEgg("archangel_spawn_egg", ModEntities.ARCHANGEL, 0xFFFFFF, 0xFFAA00);
    public static final RegistryObject<Item> SERAPHIM_EGG = regEgg("seraphim_spawn_egg", ModEntities.SERAPHIM, 0xFFF8DC, 0x00E5FF);
    public static final RegistryObject<Item> CHERUB_EGG = regEgg("cherub_spawn_egg", ModEntities.CHERUB, 0xFFF0F5, 0xFFDD55);
    public static final RegistryObject<Item> GUARDIAN_ANGEL_EGG = regEgg("guardian_angel_spawn_egg", ModEntities.GUARDIAN_ANGEL, 0xDDEEFF, 0x33AAFF);
    public static final RegistryObject<Item> FALLEN_ANGEL_EGG = regEgg("fallen_angel_spawn_egg", ModEntities.FALLEN_ANGEL, 0x22202B, 0xB80028);
    public static final RegistryObject<Item> CORRUPTED_ANGEL_EGG = regEgg("corrupted_angel_spawn_egg", ModEntities.CORRUPTED_ANGEL, 0x1A0F24, 0xCC00FF);

    public static final RegistryObject<Item> WAR_HORSEMAN_EGG = regEgg("war_horseman_spawn_egg", ModEntities.WAR_HORSEMAN, 0x8B0000, 0xFF2200);
    public static final RegistryObject<Item> PESTILENCE_HORSEMAN_EGG = regEgg("pestilence_horseman_spawn_egg", ModEntities.PESTILENCE_HORSEMAN, 0x2E4D16, 0xA8FF00);
    public static final RegistryObject<Item> FAMINE_HORSEMAN_EGG = regEgg("famine_horseman_spawn_egg", ModEntities.FAMINE_HORSEMAN, 0x3D2B1F, 0xD4AF37);
    public static final RegistryObject<Item> DEATH_HORSEMAN_EGG = regEgg("death_horseman_spawn_egg", ModEntities.DEATH_HORSEMAN, 0x0F1117, 0x7FFFD4);
    public static final RegistryObject<Item> HELL_KING_EGG = regEgg("hell_king_spawn_egg", ModEntities.HELL_KING, 0x2A0000, 0xFFAA00);
    public static final RegistryObject<Item> CELESTIAL_EMPEROR_EGG = regEgg("celestial_emperor_spawn_egg", ModEntities.CELESTIAL_EMPEROR, 0xFFFFFF, 0xFFCC00);
    public static final RegistryObject<Item> SUPREME_FALLEN_ANGEL_EGG = regEgg("supreme_fallen_angel_spawn_egg", ModEntities.SUPREME_FALLEN_ANGEL, 0x1A001A, 0xFF0055);
    public static final RegistryObject<Item> PRIMORDIAL_DEMON_EGG = regEgg("primordial_demon_spawn_egg", ModEntities.PRIMORDIAL_DEMON, 0x220000, 0xFF6600);
    public static final RegistryObject<Item> WORLD_DEVOURER_EGG = regEgg("world_devourer_spawn_egg", ModEntities.WORLD_DEVOURER, 0x110022, 0xDD00FF);
    public static final RegistryObject<Item> VOID_ENTITY_EGG = regEgg("void_entity_spawn_egg", ModEntities.VOID_ENTITY, 0x050514, 0x00CCFF);
    public static final RegistryObject<Item> APOCALYPSE_HERALD_EGG = regEgg("apocalypse_herald_spawn_egg", ModEntities.APOCALYPSE_HERALD, 0x331100, 0xFFFF00);

    public static final RegistryObject<Item> SURVIVOR_NPC_EGG = regEgg("survivor_npc_spawn_egg", ModEntities.SURVIVOR_NPC, 0x3B5998, 0xD2B48C);
    public static final RegistryObject<Item> DEMON_HUNTER_NPC_EGG = regEgg("demon_hunter_npc_spawn_egg", ModEntities.DEMON_HUNTER_NPC, 0x222222, 0xCC2222);
    public static final RegistryObject<Item> PRIEST_NPC_EGG = regEgg("priest_npc_spawn_egg", ModEntities.PRIEST_NPC, 0xEEEEEE, 0xFFD700);
    public static final RegistryObject<Item> CULTIST_NPC_EGG = regEgg("cultist_npc_spawn_egg", ModEntities.CULTIST_NPC, 0x2B0033, 0xCC0033);

    public static final RegistryObject<CreativeModeTab> APOCALYPSE_TAB = TABS.register("apocalipse_tab", () ->
            CreativeModeTab.builder()
                    .title(Component.translatable("itemGroup.apocalipse"))
                    .icon(() -> new ItemStack(APOCALYPSE_SEAL.get()))
                    .displayItems((params, out) -> ITEMS.getEntries().forEach(e -> out.accept(e.get())))
                    .build());

    private static RegistryObject<Item> regArmor(String id, ArmorMaterial mat, ArmorItem.Type type) {
        return ITEMS.register(id, () -> new ArmorItem(mat, type, new Item.Properties().rarity(Rarity.EPIC).fireResistant()));
    }

    private static <T extends net.minecraft.world.entity.Mob> RegistryObject<Item> regEgg(String id, Supplier<EntityType<T>> type, int bg, int spot) {
        return ITEMS.register(id, () -> new ForgeSpawnEggItem(type, bg, spot, new Item.Properties()));
    }

    public enum ModTier implements Tier {
        CELESTIAL(4, 2400, 10.0F, 5.5F, 22, () -> Ingredient.of(CELESTIAL_INGOT.get())),
        DEMONIC(4, 2400, 10.0F, 6.0F, 20, () -> Ingredient.of(INFERNAL_INGOT.get())),
        HORSEMAN(4, 3400, 12.0F, 7.5F, 25, () -> Ingredient.of(APOCALYPSE_CRYSTAL.get())),
        SUPREME(5, 5200, 15.0F, 9.5F, 30, () -> Ingredient.of(APOCALYPSE_CRYSTAL.get()));

        private final int level, uses, ench;
        private final float speed, dmg;
        private final Supplier<Ingredient> repair;
        ModTier(int level, int uses, float speed, float dmg, int ench, Supplier<Ingredient> repair) {
            this.level = level; this.uses = uses; this.speed = speed; this.dmg = dmg; this.ench = ench; this.repair = repair;
        }
        public int getUses() { return uses; }
        public float getSpeed() { return speed; }
        public float getAttackDamageBonus() { return dmg; }
        public int getLevel() { return level; }
        public int getEnchantmentValue() { return ench; }
        public Ingredient getRepairIngredient() { return repair.get(); }
    }

    public enum ModArmorMaterial implements ArmorMaterial {
        ANGELIC("apocalipse:angelic", 42, new int[]{4, 9, 7, 4}, 22, SoundEvents.ARMOR_EQUIP_GOLD, 3.5F, 0.1F, () -> Ingredient.of(CELESTIAL_INGOT.get())),
        DEMONIC("apocalipse:demonic", 42, new int[]{4, 9, 7, 4}, 20, SoundEvents.ARMOR_EQUIP_NETHERITE, 3.5F, 0.15F, () -> Ingredient.of(INFERNAL_INGOT.get())),
        ARCHANGEL("apocalipse:archangel", 52, new int[]{5, 11, 8, 5}, 26, SoundEvents.ARMOR_EQUIP_GOLD, 4.5F, 0.2F, () -> Ingredient.of(CELESTIAL_INGOT.get())),
        FALLEN("apocalipse:fallen", 50, new int[]{5, 10, 8, 5}, 24, SoundEvents.ARMOR_EQUIP_NETHERITE, 4.0F, 0.2F, () -> Ingredient.of(INFERNAL_INGOT.get())),
        HORSEMAN("apocalipse:horseman", 60, new int[]{6, 12, 9, 6}, 28, SoundEvents.ARMOR_EQUIP_NETHERITE, 5.0F, 0.3F, () -> Ingredient.of(APOCALYPSE_CRYSTAL.get()));

        private static final int[] BASE = {13, 15, 16, 11};
        private final String name;
        private final int dur, ench;
        private final int[] def;
        private final SoundEvent sound;
        private final float tough, kb;
        private final Supplier<Ingredient> repair;

        ModArmorMaterial(String name, int dur, int[] def, int ench, SoundEvent sound, float tough, float kb, Supplier<Ingredient> repair) {
            this.name = name; this.dur = dur; this.def = def; this.ench = ench; this.sound = sound; this.tough = tough; this.kb = kb; this.repair = repair;
        }
        public int getDurabilityForType(ArmorItem.Type t) { return BASE[t.getSlot().getIndex()] * dur; }
        public int getDefenseForType(ArmorItem.Type t) { return def[t.getSlot().getIndex()]; }
        public int getEnchantmentValue() { return ench; }
        public SoundEvent getEquipSound() { return sound; }
        public Ingredient getRepairIngredient() { return repair.get(); }
        public String getName() { return name; }
        public float getToughness() { return tough; }
        public float getKnockbackResistance() { return kb; }
    }

    public static class ApocalypseWeaponItem extends SwordItem {
        private final int mode;
        public ApocalypseWeaponItem(Tier tier, int atk, float spd, int mode) {
            super(tier, atk, spd, new Item.Properties().rarity(Rarity.EPIC).fireResistant());
            this.mode = mode;
        }

        @Override
        public boolean hurtEnemy(ItemStack stack, LivingEntity target, LivingEntity attacker) {
            if (!attacker.level().isClientSide && attacker.level() instanceof ServerLevel sl) {
                switch (mode) {
                    case 0 -> { if (target instanceof DemonEntity) target.hurt(sl.damageSources().magic(), 8.0F); sl.sendParticles(ParticleTypes.END_ROD, target.getX(), target.getY() + 1, target.getZ(), 10, 0.3, 0.5, 0.3, 0.05); }
                    case 1 -> { target.setSecondsOnFire(6); target.addEffect(new MobEffectInstance(MobEffects.WITHER, 60, 0)); }
                    case 2 -> { target.setSecondsOnFire(8); attacker.addEffect(new MobEffectInstance(MobEffects.DAMAGE_BOOST, 80, 1)); }
                    case 3 -> { target.addEffect(new MobEffectInstance(MobEffects.HUNGER, 140, 2)); target.addEffect(new MobEffectInstance(MobEffects.WEAKNESS, 100, 1)); attacker.heal(3.0F); }
                    case 4 -> { target.addEffect(new MobEffectInstance(MobEffects.WITHER, 120, 2)); if (target.getHealth() < target.getMaxHealth() * 0.25F) target.hurt(sl.damageSources().wither(), 14.0F); }
                    case 5 -> { target.setSecondsOnFire(12); sl.sendParticles(ParticleTypes.FLAME, target.getX(), target.getY() + 1, target.getZ(), 22, 0.5, 0.5, 0.5, 0.1); }
                    case 6 -> { LightningBolt b = EntityType.LIGHTNING_BOLT.create(sl); if (b != null) { b.moveTo(target.getX(), target.getY(), target.getZ()); sl.addFreshEntity(b); } attacker.heal(3.0F); }
                    case 7 -> { target.addEffect(new MobEffectInstance(MobEffects.DARKNESS, 100, 0)); target.addEffect(new MobEffectInstance(MobEffects.WITHER, 100, 1)); }
                    case 8 -> { target.addEffect(new MobEffectInstance(MobEffects.LEVITATION, 40, 0)); target.hurt(sl.damageSources().magic(), 6.0F); sl.sendParticles(ParticleTypes.PORTAL, target.getX(), target.getY() + 1, target.getZ(), 18, 0.4, 0.6, 0.4, 0.1); }
                }
            }
            return super.hurtEnemy(stack, target, attacker);
        }
    }

    public static class PestilenceBowItem extends BowItem {
        public PestilenceBowItem(Properties props) { super(props); }
        @Override
        public AbstractArrow customArrow(AbstractArrow arrow) {
            if (arrow instanceof Arrow a) {
                a.addEffect(new MobEffectInstance(MobEffects.POISON, 180, 1));
                a.addEffect(new MobEffectInstance(MobEffects.WEAKNESS, 120, 0));
            }
            arrow.setBaseDamage(arrow.getBaseDamage() + 4.0D);
            return arrow;
        }
    }

    public static class MagicStaffItem extends Item {
        private final int kind; // 0 = sacred, 1 = infernal, 2 = apocalypse
        public MagicStaffItem(int kind, Properties props) { super(props); this.kind = kind; }

        @Override
        public InteractionResultHolder<ItemStack> use(Level level, Player player, InteractionHand hand) {
            ItemStack st = player.getItemInHand(hand);
            if (!level.isClientSide && level instanceof ServerLevel sl) {
                Vec3 look = player.getLookAngle(), eye = player.getEyePosition();
                if (kind == 0) {
                    for (int i = 1; i <= 20; i++) {
                        Vec3 p = eye.add(look.scale(i));
                        sl.sendParticles(ParticleTypes.END_ROD, p.x, p.y, p.z, 2, 0.1, 0.1, 0.1, 0.01);
                        for (LivingEntity e : sl.getEntitiesOfClass(LivingEntity.class, player.getBoundingBox().move(look.scale(i)).inflate(1.3), en -> en != player && en.isAlive())) {
                            e.hurt(sl.damageSources().magic(), 12.0F);
                        }
                    }
                    sl.playSound(null, player.blockPosition(), ModSounds.POWER_CELESTIAL.get(), SoundSource.PLAYERS, 0.9F, 1.2F);
                } else if (kind == 1) {
                    SmallFireball fb = new SmallFireball(sl, player, look.x, look.y, look.z);
                    fb.setPos(eye.x + look.x, eye.y - 0.1, eye.z + look.z);
                    sl.addFreshEntity(fb);
                    sl.playSound(null, player.blockPosition(), ModSounds.POWER_DEMONIC.get(), SoundSource.PLAYERS, 0.9F, 0.9F);
                } else {
                    for (int i = -1; i <= 1; i++) {
                        Vec3 d = look.yRot(i * 0.2F);
                        SmallFireball fb = new SmallFireball(sl, player, d.x, d.y, d.z);
                        fb.setPos(eye.x + d.x, eye.y - 0.1, eye.z + d.z);
                        sl.addFreshEntity(fb);
                    }
                    Vec3 strike = eye.add(look.scale(14.0D));
                    LightningBolt bolt = EntityType.LIGHTNING_BOLT.create(sl);
                    if (bolt != null) { bolt.moveTo(strike.x, player.getY(), strike.z); sl.addFreshEntity(bolt); }
                    sl.playSound(null, player.blockPosition(), ModSounds.APOCALYPSE_HORN.get(), SoundSource.PLAYERS, 0.9F, 1.1F);
                }
                st.hurtAndBreak(1, player, p -> p.broadcastBreakEvent(hand));
                player.getCooldowns().addCooldown(this, 24);
            }
            return InteractionResultHolder.sidedSuccess(st, level.isClientSide);
        }
    }

    public static class GrimoireItem extends Item {
        public GrimoireItem(Properties props) { super(props); }
        @Override
        public InteractionResultHolder<ItemStack> use(Level level, Player player, InteractionHand hand) {
            if (level.isClientSide) DistExecutor.unsafeRunWhenOn(Dist.CLIENT, () -> ClientHooks::openMenu);
            return InteractionResultHolder.sidedSuccess(player.getItemInHand(hand), level.isClientSide);
        }
    }

    public static class ApocalypseSealItem extends Item {
        public ApocalypseSealItem(Properties props) { super(props); }
        @Override
        public InteractionResultHolder<ItemStack> use(Level level, Player player, InteractionHand hand) {
            ItemStack st = player.getItemInHand(hand);
            if (!level.isClientSide && level instanceof ServerLevel sl) {
                ApocalypseSavedData d = ApocalypseSavedData.get(sl.getServer());
                if (!d.active) { d.active = true; d.stage = 1; d.startDay = sl.getDayTime() / 24000L; }
                else if (d.stage < 7) { d.stage++; }
                d.syncAll(sl.getServer());
                sl.getServer().getPlayerList().broadcastSystemMessage(
                        Component.literal("SELO " + d.stage + " DO APOCALIPSE FOI ROMPIDO!").withStyle(ChatFormatting.DARK_RED, ChatFormatting.BOLD), false);
                sl.playSound(null, player.blockPosition(), ModSounds.APOCALYPSE_HORN.get(), SoundSource.MASTER, 1.5F, 1.0F);
                if (!player.isCreative()) st.shrink(1);
                player.getCooldowns().addCooldown(this, 40);
            }
            return InteractionResultHolder.sidedSuccess(st, level.isClientSide);
        }
    }

    public static class BossSealItem extends Item {
        private final ApocalypseBossEntity.Kind kind;
        public BossSealItem(ApocalypseBossEntity.Kind kind) { super(new Item.Properties().stacksTo(16).rarity(Rarity.EPIC).fireResistant()); this.kind = kind; }
        @Override
        public InteractionResultHolder<ItemStack> use(Level level, Player player, InteractionHand hand) {
            ItemStack st = player.getItemInHand(hand);
            if (!level.isClientSide && level instanceof ServerLevel sl) {
                Vec3 pos = player.position().add(player.getLookAngle().scale(6.0D));
                ApocalypseBossEntity.spawnBossWithRitual(sl, BlockPos.containing(pos.x, player.getY(), pos.z), kind);
                if (!player.isCreative()) st.shrink(1);
                player.getCooldowns().addCooldown(this, 60);
            }
            return InteractionResultHolder.sidedSuccess(st, level.isClientSide);
        }
    }

    public static class DimensionKeyItem extends Item {
        private final ResourceKey<Level> target;
        public DimensionKeyItem(ResourceKey<Level> target) { super(new Item.Properties().stacksTo(1).rarity(Rarity.EPIC).fireResistant()); this.target = target; }
        @Override
        public InteractionResultHolder<ItemStack> use(Level level, Player player, InteractionHand hand) {
            ItemStack st = player.getItemInHand(hand);
            if (!level.isClientSide && player instanceof ServerPlayer sp && ModDimensions.teleportPlayer(sp, target)) {
                player.getCooldowns().addCooldown(this, 100);
            }
            return InteractionResultHolder.sidedSuccess(st, level.isClientSide);
        }
    }

    public static class RelicItem extends Item {
        private final int kind;
        public RelicItem(int kind, Properties props) { super(props); this.kind = kind; }
        @Override
        public InteractionResultHolder<ItemStack> use(Level level, Player player, InteractionHand hand) {
            ItemStack st = player.getItemInHand(hand);
            if (!level.isClientSide && player instanceof ServerPlayer sp) {
                sp.getCapability(PlayerDataProvider.CAPABILITY).ifPresent(d -> {
                    switch (kind) {
                        case 0 -> { d.addCorruption(-40); d.addCelestialRep(35); d.energy = d.maxEnergy; d.addXp(140); sp.heal(16); sp.addEffect(new MobEffectInstance(MobEffects.REGENERATION, 240, 1)); }
                        case 1 -> { d.addCorruption(25); d.addDemonicRep(40); d.energy = d.maxEnergy; d.addXp(180); sp.addEffect(new MobEffectInstance(MobEffects.DAMAGE_BOOST, 300, 1)); }
                        case 2 -> { d.energy = d.maxEnergy; d.skillPoints += 2; d.addXp(500); sp.addEffect(new MobEffectInstance(MobEffects.ABSORPTION, 600, 3)); sp.addEffect(new MobEffectInstance(MobEffects.DAMAGE_BOOST, 600, 2)); }
                        case 3 -> { d.addCorruption(-60); sp.removeEffect(MobEffects.WITHER); sp.removeEffect(MobEffects.POISON); sp.heal(sp.getMaxHealth()); }
                        case 4 -> { d.addCorruption(35); sp.addEffect(new MobEffectInstance(MobEffects.DAMAGE_BOOST, 400, 2)); sp.addEffect(new MobEffectInstance(MobEffects.MOVEMENT_SPEED, 400, 1)); sp.addEffect(new MobEffectInstance(MobEffects.FIRE_RESISTANCE, 400, 0)); }
                    }
                    ModNetwork.syncPlayer(sp, d);
                });
                if (!player.isCreative()) st.shrink(1);
            }
            return InteractionResultHolder.sidedSuccess(st, level.isClientSide);
        }
    }
}
""")

write_file("src/main/java/com/apocalipse/world/ModWorldGen.java", """
package com.apocalipse.world;

import com.apocalipse.ApocalipseMod;
import com.apocalipse.config.ApocalypseConfig;
import com.apocalipse.entity.ModEntities;
import com.apocalipse.registry.ModBlocks;
import com.apocalipse.registry.ModItems;
import net.minecraft.core.BlockPos;
import net.minecraft.util.RandomSource;
import net.minecraft.world.entity.Mob;
import net.minecraft.world.item.ItemStack;
import net.minecraft.world.item.Items;
import net.minecraft.world.level.WorldGenLevel;
import net.minecraft.world.level.block.Blocks;
import net.minecraft.world.level.block.entity.BlockEntity;
import net.minecraft.world.level.block.entity.ChestBlockEntity;
import net.minecraft.world.level.block.state.BlockState;
import net.minecraft.world.level.levelgen.feature.Feature;
import net.minecraft.world.level.levelgen.feature.FeaturePlaceContext;
import net.minecraft.world.level.levelgen.feature.configurations.NoneFeatureConfiguration;
import net.minecraftforge.registries.DeferredRegister;
import net.minecraftforge.registries.ForgeRegistries;
import net.minecraftforge.registries.RegistryObject;

public class ModWorldGen {
    public static final DeferredRegister<Feature<?>> FEATURES =
            DeferredRegister.create(ForgeRegistries.FEATURES, ApocalipseMod.MOD_ID);

    public static final RegistryObject<Feature<NoneFeatureConfiguration>> APOCALYPSE_STRUCTURE =
            FEATURES.register("apocalypse_structure", ApocalypseStructureFeature::new);

    public static class ApocalypseStructureFeature extends Feature<NoneFeatureConfiguration> {
        public ApocalypseStructureFeature() { super(NoneFeatureConfiguration.CODEC); }

        @Override
        public boolean place(FeaturePlaceContext<NoneFeatureConfiguration> ctx) {
            if (!ApocalypseConfig.ENABLE_STRUCTURES.get()) return false;
            WorldGenLevel level = ctx.level();
            BlockPos o = ctx.origin();
            RandomSource rand = ctx.random();

            if (o.getY() < 52 || level.getBlockState(o.below()).isAir() || !level.getFluidState(o.below()).isEmpty()) return false;

            var dim = level.getLevel().dimension();
            int type;
            if (dim.equals(ModDimensions.CELESTIAL)) type = 2;       // Templo Celestial
            else if (dim.equals(ModDimensions.INFERNAL)) type = rand.nextBoolean() ? 3 : 4; // Fortaleza ou Castelo Infernal
            else if (dim.equals(ModDimensions.APOCALYPSE)) type = rand.nextBoolean() ? 1 : 6; // Catedral ou Altar
            else type = rand.nextInt(8); // 8 estruturas variadas no Overworld!

            BlockState wall = switch (type) {
                case 2 -> ModBlocks.SACRED_STONE.get().defaultBlockState();
                case 3, 4 -> ModBlocks.INFERNAL_STONE.get().defaultBlockState();
                case 5 -> Blocks.STONE_BRICKS.defaultBlockState();
                case 1, 6 -> ModBlocks.APOCALYPSE_BRICK.get().defaultBlockState();
                default -> Blocks.CRACKED_STONE_BRICKS.defaultBlockState();
            };
            BlockState pillar = switch (type) {
                case 2 -> Blocks.GOLD_BLOCK.defaultBlockState();
                case 3, 4 -> Blocks.BLACKSTONE.defaultBlockState();
                case 5 -> Blocks.OAK_LOG.defaultBlockState();
                default -> Blocks.OBSIDIAN.defaultBlockState();
            };
            BlockState light = (type == 2 || type == 5) ? Blocks.GLOWSTONE.defaultBlockState() : Blocks.SOUL_LANTERN.defaultBlockState();

            int r = (type == 1 || type == 4) ? 5 : 4;
            int h = (type == 1 || type == 4) ? 9 : (type == 6 ? 4 : 6);

            for (int dx = -r; dx <= r; dx++) {
                for (int dz = -r; dz <= r; dz++) {
                    level.setBlock(o.offset(dx, -1, dz), wall, 2);
                    level.setBlock(o.offset(dx, 0, dz), wall, 2);
                    for (int dy = 1; dy <= h; dy++) {
                        boolean corner = Math.abs(dx) == r && Math.abs(dz) == r;
                        boolean edge = Math.abs(dx) == r || Math.abs(dz) == r;
                        boolean door = dx == 0 && dz == r && dy <= 3;
                        if (corner) {
                            level.setBlock(o.offset(dx, dy, dz), pillar, 2);
                        } else if (type != 6 && edge && !door && (dy == 1 || dy == h || rand.nextFloat() < 0.78F)) {
                            level.setBlock(o.offset(dx, dy, dz), wall, 2);
                        } else {
                            level.setBlock(o.offset(dx, dy, dz), Blocks.AIR.defaultBlockState(), 2);
                        }
                    }
                    if (type != 6 && Math.abs(dx) <= r - 1 && Math.abs(dz) <= r - 1) {
                        level.setBlock(o.offset(dx, h, dz), wall, 2);
                    }
                }
            }

            // Centro especial
            if (type == 5) {
                level.setBlock(o.offset(0, 1, 0), ModBlocks.SURVIVOR_BEACON.get().defaultBlockState(), 2);
            } else if (type == 7) {
                BlockState portal = rand.nextInt(3) == 0 ? ModBlocks.CELESTIAL_PORTAL_BLOCK.get().defaultBlockState()
                        : (rand.nextBoolean() ? ModBlocks.INFERNAL_PORTAL_BLOCK.get().defaultBlockState() : ModBlocks.APOCALYPSE_PORTAL_BLOCK.get().defaultBlockState());
                level.setBlock(o.offset(0, 1, 0), portal, 2);
            } else {
                level.setBlock(o.offset(0, 1, 0), ModBlocks.SUMMONING_ALTAR.get().defaultBlockState(), 2);
            }
            level.setBlock(o.offset(-2, 1, -2), light, 2);
            level.setBlock(o.offset(2, 1, -2), light, 2);

            // Bau com loot
            BlockPos cp = o.offset(0, 1, -2);
            level.setBlock(cp, Blocks.CHEST.defaultBlockState(), 2);
            BlockEntity be = level.getBlockEntity(cp);
            if (be instanceof ChestBlockEntity chest) {
                chest.setItem(0, new ItemStack(ModItems.APOCALYPSE_GRIMOIRE.get()));
                chest.setItem(1, new ItemStack(type == 2 || type == 5 ? ModItems.CELESTIAL_INGOT.get() : ModItems.INFERNAL_INGOT.get(), 2 + rand.nextInt(3)));
                chest.setItem(2, new ItemStack(ModItems.APOCALYPSE_CRYSTAL.get(), 1 + rand.nextInt(2)));
                chest.setItem(3, new ItemStack(type == 2 || type == 5 ? ModItems.DIVINE_RELIC.get() : ModItems.CURSED_ARTIFACT.get()));
                chest.setItem(4, new ItemStack(Items.GOLDEN_APPLE, 2));
                if (rand.nextFloat() < 0.55F) {
                    var seal = switch (rand.nextInt(6)) {
                        case 0 -> ModItems.WAR_SEAL.get();
                        case 1 -> ModItems.PESTILENCE_SEAL.get();
                        case 2 -> ModItems.FAMINE_SEAL.get();
                        case 3 -> ModItems.DEATH_SEAL.get();
                        case 4 -> ModItems.HELL_KING_SEAL.get();
                        default -> ModItems.CELESTIAL_EMPEROR_SEAL.get();
                    };
                    chest.setItem(5, new ItemStack(seal));
                }
            }

            // Guardioes / NPCs da estrutura
            Mob guard = switch (type) {
                case 2 -> (rand.nextBoolean() ? ModEntities.WARRIOR_ANGEL.get() : ModEntities.ARCHANGEL.get()).create(level.getLevel());
                case 3 -> ModEntities.DEMON_GENERAL.get().create(level.getLevel());
                case 4 -> ModEntities.HELL_PRINCE.get().create(level.getLevel());
                case 5 -> ModEntities.SURVIVOR_NPC.get().create(level.getLevel());
                case 0 -> ModEntities.PRIEST_NPC.get().create(level.getLevel());
                case 1 -> ModEntities.FALLEN_ANGEL.get().create(level.getLevel());
                default -> ModEntities.CULTIST_NPC.get().create(level.getLevel());
            };
            if (guard != null) {
                guard.moveTo(o.getX() + 1.5, o.getY() + 1.0, o.getZ() + 1.5, 0, 0);
                guard.setPersistenceRequired();
                level.addFreshEntity(guard);
            }
            if (type == 5) {
                Mob hunter = ModEntities.DEMON_HUNTER_NPC.get().create(level.getLevel());
                if (hunter != null) {
                    hunter.moveTo(o.getX() - 1.5, o.getY() + 1.0, o.getZ() + 1.5, 0, 0);
                    hunter.setPersistenceRequired();
                    level.addFreshEntity(hunter);
                }
            }
            return true;
        }
    }
}
""")

write_file("src/main/java/com/apocalipse/event/ApocalypseEventHandler.java", """
package com.apocalipse.event;

import com.apocalipse.ApocalipseMod;
import com.apocalipse.capability.PlayerApocalypseData;
import com.apocalipse.capability.PlayerDataProvider;
import com.apocalipse.config.ApocalypseConfig;
import com.apocalipse.entity.AngelEntity;
import com.apocalipse.entity.ApocalypseBossEntity;
import com.apocalipse.entity.DemonEntity;
import com.apocalipse.entity.ModEntities;
import com.apocalipse.network.ModNetwork;
import com.apocalipse.power.PowerSystem;
import com.apocalipse.registry.ModBlocks;
import com.apocalipse.registry.ModItems;
import com.apocalipse.registry.ModSounds;
import com.apocalipse.world.ApocalypseSavedData;
import com.apocalipse.world.ModDimensions;
import com.mojang.brigadier.arguments.IntegerArgumentType;
import com.mojang.brigadier.arguments.StringArgumentType;
import net.minecraft.ChatFormatting;
import net.minecraft.commands.Commands;
import net.minecraft.core.BlockPos;
import net.minecraft.core.particles.ParticleTypes;
import net.minecraft.network.chat.Component;
import net.minecraft.resources.ResourceLocation;
import net.minecraft.server.MinecraftServer;
import net.minecraft.server.level.ServerLevel;
import net.minecraft.server.level.ServerPlayer;
import net.minecraft.sounds.SoundEvent;
import net.minecraft.sounds.SoundSource;
import net.minecraft.util.RandomSource;
import net.minecraft.world.effect.MobEffectInstance;
import net.minecraft.world.effect.MobEffects;
import net.minecraft.world.entity.Entity;
import net.minecraft.world.entity.EntityType;
import net.minecraft.world.entity.EquipmentSlot;
import net.minecraft.world.entity.LightningBolt;
import net.minecraft.world.entity.LivingEntity;
import net.minecraft.world.entity.MobCategory;
import net.minecraft.world.entity.player.Player;
import net.minecraft.world.entity.projectile.SmallFireball;
import net.minecraft.world.level.block.Blocks;
import net.minecraftforge.common.capabilities.RegisterCapabilitiesEvent;
import net.minecraftforge.event.AttachCapabilitiesEvent;
import net.minecraftforge.event.RegisterCommandsEvent;
import net.minecraftforge.event.TickEvent;
import net.minecraftforge.event.entity.living.LivingDeathEvent;
import net.minecraftforge.event.entity.player.PlayerEvent;
import net.minecraftforge.eventbus.api.SubscribeEvent;
import net.minecraftforge.network.PacketDistributor;

public class ApocalypseEventHandler {
    private static final String[] WORLD_EVENTS = {
            "BLOOD_MOON", "SOLAR_ECLIPSE", "LUNAR_ECLIPSE", "FIRE_RAIN", "METEOR_SHOWER",
            "EARTHQUAKE", "DEMON_INVASION", "CELESTIAL_INVASION", "ANGEL_VS_DEMON_WAR", "HORSEMAN_ARRIVAL"
    };

    public static void registerCapabilities(RegisterCapabilitiesEvent event) {
        event.register(PlayerApocalypseData.class);
    }

    @SubscribeEvent
    public void attachCapabilities(AttachCapabilitiesEvent<Entity> event) {
        if (event.getObject() instanceof Player) {
            event.addCapability(new ResourceLocation(ApocalipseMod.MOD_ID, "player_data"), new PlayerDataProvider());
        }
    }

    @SubscribeEvent
    public void onPlayerClone(PlayerEvent.Clone event) {
        event.getOriginal().reviveCaps();
        event.getOriginal().getCapability(PlayerDataProvider.CAPABILITY).ifPresent(oldD ->
                event.getEntity().getCapability(PlayerDataProvider.CAPABILITY).ifPresent(newD -> {
                    newD.copyFrom(oldD);
                    if (event.getEntity() instanceof ServerPlayer sp) {
                        PowerSystem.applyTransformationAttributes(sp, newD);
                        ModNetwork.syncPlayer(sp, newD);
                    }
                }));
        event.getOriginal().invalidateCaps();
    }

    @SubscribeEvent
    public void onPlayerLogin(PlayerEvent.PlayerLoggedInEvent event) {
        if (event.getEntity() instanceof ServerPlayer sp) {
            syncAllToPlayer(sp);
            sp.displayClientMessage(Component.literal("Apocalipse: Os Sete Selos ativo! Pressione [K] (Menu), [R] (Poder), [V] (Transformacao).").withStyle(ChatFormatting.GOLD), false);
        }
    }

    @SubscribeEvent
    public void onDimChange(PlayerEvent.PlayerChangedDimensionEvent event) {
        if (event.getEntity() instanceof ServerPlayer sp) syncAllToPlayer(sp);
    }

    private void syncAllToPlayer(ServerPlayer sp) {
        ApocalypseSavedData wd = ApocalypseSavedData.get(sp.server);
        ModNetwork.CHANNEL.send(PacketDistributor.PLAYER.with(() -> sp),
                new ModNetwork.SyncWorldPacket(wd.active, wd.stage, wd.currentEvent, wd.eventTicks, wd.bossesDefeated));
        sp.getCapability(PlayerDataProvider.CAPABILITY).ifPresent(d -> {
            PowerSystem.applyTransformationAttributes(sp, d);
            ModNetwork.syncPlayer(sp, d);
        });
    }

    @SubscribeEvent
    public void onServerTick(TickEvent.ServerTickEvent event) {
        if (event.phase != TickEvent.Phase.END) return;
        MinecraftServer server = event.getServer();
        ServerLevel ov = server.overworld();
        ApocalypseSavedData data = ApocalypseSavedData.get(server);

        long day = ov.getDayTime() / 24000L;
        int autoDay = ApocalypseConfig.AUTO_START_DAY.get();
        if (!data.active && autoDay > 0 && day >= autoDay) {
            data.active = true; data.stage = 1; data.startDay = day;
            data.syncAll(server);
            broadcast(server, "O APOCALIPSE COMECOU! O PRIMEIRO SELO FOI ROMPIDO!", ChatFormatting.DARK_RED);
            playGlobal(server, ModSounds.APOCALYPSE_HORN.get());
        }
        if (!data.active) return;

        if (ov.getGameTime() % 200 == 0 && data.stage < 7) {
            long passed = Math.max(0L, day - data.startDay);
            int target = Math.min(7, 1 + (int) (passed / Math.max(1, ApocalypseConfig.DAYS_PER_STAGE.get())));
            if (target > data.stage) {
                data.stage = target;
                data.syncAll(server);
                broadcast(server, "SELO " + data.stage + "/7 DO APOCALIPSE FOI ABERTO! O MUNDO TREME!", ChatFormatting.DARK_RED);
                playGlobal(server, ModSounds.APOCALYPSE_HORN.get());
            }
        }

        if (data.eventTicks > 0) {
            data.eventTicks--;
            tickActiveEvent(server, data);
            if (data.eventTicks == 0) {
                broadcast(server, "O evento " + translateEvent(data.currentEvent) + " chegou ao fim.", ChatFormatting.GRAY);
                data.currentEvent = "NONE";
                data.syncAll(server);
            }
        } else {
            data.eventCooldown--;
            if (data.eventCooldown <= 0) {
                int maxIdx = (data.stage >= 4 && ApocalypseConfig.ENABLE_BOSS_EVENTS.get()) ? WORLD_EVENTS.length : WORLD_EVENTS.length - 1;
                startWorldEvent(server, data, WORLD_EVENTS[ov.random.nextInt(maxIdx)], 2400);
                data.eventCooldown = Math.max(2400, ApocalypseConfig.EVENT_FREQUENCY_TICKS.get() - data.stage * 700);
            }
        }
    }

    public static void startWorldEvent(MinecraftServer server, ApocalypseSavedData data, String ev, int duration) {
        data.currentEvent = ev;
        data.eventTicks = duration;
        data.syncAll(server);
        broadcast(server, "EVENTO MUNDIAL: " + translateEvent(ev) + "!", ChatFormatting.RED);
        playGlobal(server, ev.equals("EARTHQUAKE") ? ModSounds.EARTHQUAKE_RUMBLE.get()
                : (ev.equals("METEOR_SHOWER") ? ModSounds.METEOR_IMPACT.get() : ModSounds.APOCALYPSE_HORN.get()));

        if (ev.equals("HORSEMAN_ARRIVAL") && !server.getPlayerList().getPlayers().isEmpty()) {
            ServerPlayer sp = server.getPlayerList().getPlayers().get(0);
            ApocalypseBossEntity.Kind[] arr = {
                    ApocalypseBossEntity.Kind.WAR, ApocalypseBossEntity.Kind.PESTILENCE,
                    ApocalypseBossEntity.Kind.FAMINE, ApocalypseBossEntity.Kind.DEATH, ApocalypseBossEntity.Kind.APOCALYPSE_HERALD
            };
            ApocalypseBossEntity.spawnBossWithRitual(sp.serverLevel(), sp.blockPosition().offset(12, 1, 12), arr[sp.getRandom().nextInt(arr.length)]);
        }
    }

    private void tickActiveEvent(MinecraftServer server, ApocalypseSavedData data) {
        long t = server.overworld().getGameTime();
        int maxSpawns = Math.max(4, (int) (8 * ApocalypseConfig.SPAWN_INTENSITY.get()));
        for (ServerPlayer sp : server.getPlayerList().getPlayers()) {
            ServerLevel sl = sp.serverLevel();
            RandomSource r = sl.random;

            // Corrupcao progressiva do solo nos selos finais
            if (data.stage >= 5 && t % 60 == 0) {
                BlockPos below = sp.blockPosition().offset(r.nextInt(17) - 8, -1, r.nextInt(17) - 8);
                if (sl.getBlockState(below).is(Blocks.GRASS_BLOCK) || sl.getBlockState(below).is(Blocks.DIRT)) {
                    sl.setBlockAndUpdate(below, ModBlocks.CORRUPTED_EARTH.get().defaultBlockState());
                }
            }

            switch (data.currentEvent) {
                case "FIRE_RAIN", "METEOR_SHOWER" -> {
                    int freq = data.currentEvent.equals("METEOR_SHOWER") ? 18 : 12;
                    if (t % freq == 0) {
                        double x = sp.getX() + (r.nextDouble() - 0.5) * 36.0;
                        double z = sp.getZ() + (r.nextDouble() - 0.5) * 36.0;
                        SmallFireball fb = new SmallFireball(sl, x, sp.getY() + 28.0, z, 0, -1.0, 0);
                        sl.addFreshEntity(fb);
                    }
                }
                case "EARTHQUAKE" -> {
                    if (t % 10 == 0) {
                        sp.push((r.nextDouble() - 0.5) * 0.35, 0.14, (r.nextDouble() - 0.5) * 0.35);
                        sp.hurtMarked = true;
                        sl.sendParticles(ParticleTypes.CAMPFIRE_COSY_SMOKE, sp.getX(), sp.getY(), sp.getZ(), 12, 3.5, 0.2, 3.5, 0.05);
                    }
                }
                case "DEMON_INVASION" -> {
                    if (t % 90 == 0 && sl.getEntitiesOfClass(DemonEntity.class, sp.getBoundingBox().inflate(34)).size() < maxSpawns) {
                        EntityType<DemonEntity> dt = switch (r.nextInt(5)) {
                            case 0 -> ModEntities.SHADOW_DEMON.get();
                            case 1 -> ModEntities.FIRE_DEMON.get();
                            case 2 -> ModEntities.FLYING_DEMON.get();
                            case 3 -> ModEntities.INVISIBLE_DEMON.get();
                            default -> ModEntities.LESSER_DEMON.get();
                        };
                        DemonEntity d = dt.create(sl);
                        if (d != null) { d.moveTo(sp.getX() + (r.nextBoolean() ? 15 : -15), sp.getY() + 2, sp.getZ() + (r.nextBoolean() ? 15 : -15)); sl.addFreshEntity(d); }
                    }
                }
                case "CELESTIAL_INVASION" -> {
                    if (t % 110 == 0 && sl.getEntitiesOfClass(AngelEntity.class, sp.getBoundingBox().inflate(34)).size() < maxSpawns) {
                        AngelEntity a = (r.nextInt(3) == 0 ? ModEntities.SERAPHIM.get() : (r.nextBoolean() ? ModEntities.WARRIOR_ANGEL.get() : ModEntities.ARCHANGEL.get())).create(sl);
                        if (a != null) { a.moveTo(sp.getX() + 12, sp.getY() + 4, sp.getZ() + 12); sl.addFreshEntity(a); }
                    }
                }
                case "ANGEL_VS_DEMON_WAR" -> {
                    if (t % 100 == 0) {
                        if (sl.getEntitiesOfClass(DemonEntity.class, sp.getBoundingBox().inflate(36)).size() < 5) {
                            DemonEntity d = (r.nextBoolean() ? ModEntities.LESSER_DEMON.get() : ModEntities.FIRE_DEMON.get()).create(sl);
                            if (d != null) { d.moveTo(sp.getX() + 14, sp.getY() + 1, sp.getZ()); sl.addFreshEntity(d); }
                        }
                        if (sl.getEntitiesOfClass(AngelEntity.class, sp.getBoundingBox().inflate(36)).size() < 5) {
                            AngelEntity a = ModEntities.WARRIOR_ANGEL.get().create(sl);
                            if (a != null) { a.moveTo(sp.getX() - 14, sp.getY() + 1, sp.getZ()); sl.addFreshEntity(a); }
                        }
                    }
                }
                case "BLOOD_MOON", "SOLAR_ECLIPSE", "LUNAR_ECLIPSE" -> {
                    if (t % 80 == 0 && r.nextFloat() < 0.4F) {
                        LightningBolt b = EntityType.LIGHTNING_BOLT.create(sl);
                        if (b != null) { b.setVisualOnly(true); b.moveTo(sp.getX() + (r.nextDouble() - 0.5) * 35, sp.getY(), sp.getZ() + (r.nextDouble() - 0.5) * 35); sl.addFreshEntity(b); }
                    }
                }
            }
        }
    }

    @SubscribeEvent
    public void onPlayerTick(TickEvent.PlayerTickEvent event) {
        if (event.phase != TickEvent.Phase.END || !(event.player instanceof ServerPlayer sp)) return;

        sp.getCapability(PlayerDataProvider.CAPABILITY).ifPresent(d -> {
            if (d.cooldown > 0) d.cooldown--;
            float regen = (float) (0.28D * ApocalypseConfig.ENERGY_REGEN_MULTIPLIER.get());
            if (d.energy < d.maxEnergy) d.energy = Math.min(d.maxEnergy, d.energy + regen);

            PowerSystem.tickTransformationEffects(sp, d);

            // Bonus de Armaduras Completas (5 conjuntos)
            if (sp.tickCount % 40 == 0) {
                if (hasSet(sp, ModItems.ANGELIC_HELMET.get(), ModItems.ANGELIC_CHESTPLATE.get(), ModItems.ANGELIC_LEGGINGS.get(), ModItems.ANGELIC_BOOTS.get())) {
                    sp.addEffect(new MobEffectInstance(MobEffects.REGENERATION, 80, 0, true, false));
                    sp.addEffect(new MobEffectInstance(MobEffects.SLOW_FALLING, 80, 0, true, false));
                } else if (hasSet(sp, ModItems.DEMONIC_HELMET.get(), ModItems.DEMONIC_CHESTPLATE.get(), ModItems.DEMONIC_LEGGINGS.get(), ModItems.DEMONIC_BOOTS.get())) {
                    sp.addEffect(new MobEffectInstance(MobEffects.FIRE_RESISTANCE, 80, 0, true, false));
                    sp.addEffect(new MobEffectInstance(MobEffects.DAMAGE_BOOST, 80, 0, true, false));
                } else if (hasSet(sp, ModItems.ARCHANGEL_HELMET.get(), ModItems.ARCHANGEL_CHESTPLATE.get(), ModItems.ARCHANGEL_LEGGINGS.get(), ModItems.ARCHANGEL_BOOTS.get())) {
                    sp.addEffect(new MobEffectInstance(MobEffects.REGENERATION, 80, 1, true, false));
                    sp.addEffect(new MobEffectInstance(MobEffects.DAMAGE_RESISTANCE, 80, 0, true, false));
                } else if (hasSet(sp, ModItems.FALLEN_HELMET.get(), ModItems.FALLEN_CHESTPLATE.get(), ModItems.FALLEN_LEGGINGS.get(), ModItems.FALLEN_BOOTS.get())) {
                    sp.addEffect(new MobEffectInstance(MobEffects.NIGHT_VISION, 240, 0, true, false));
                    sp.addEffect(new MobEffectInstance(MobEffects.MOVEMENT_SPEED, 80, 1, true, false));
                    sp.addEffect(new MobEffectInstance(MobEffects.DAMAGE_BOOST, 80, 1, true, false));
                } else if (hasSet(sp, ModItems.HORSEMAN_HELMET.get(), ModItems.HORSEMAN_CHESTPLATE.get(), ModItems.HORSEMAN_LEGGINGS.get(), ModItems.HORSEMAN_BOOTS.get())) {
                    sp.addEffect(new MobEffectInstance(MobEffects.DAMAGE_RESISTANCE, 80, 1, true, false));
                    sp.addEffect(new MobEffectInstance(MobEffects.FIRE_RESISTANCE, 80, 0, true, false));
                    sp.addEffect(new MobEffectInstance(MobEffects.MOVEMENT_SPEED, 80, 1, true, false));
                }
            }
            if (sp.tickCount % 20 == 0) ModNetwork.syncPlayer(sp, d);
        });
    }

    private boolean hasSet(ServerPlayer sp, Object h, Object c, Object l, Object b) {
        return sp.getItemBySlot(EquipmentSlot.HEAD).getItem() == h && sp.getItemBySlot(EquipmentSlot.CHEST).getItem() == c
                && sp.getItemBySlot(EquipmentSlot.LEGS).getItem() == l && sp.getItemBySlot(EquipmentSlot.FEET).getItem() == b;
    }

    @SubscribeEvent
    public void onLivingDeath(LivingDeathEvent event) {
        if (event.getSource().getEntity() instanceof ServerPlayer sp) {
            LivingEntity dead = event.getEntity();
            sp.getCapability(PlayerDataProvider.CAPABILITY).ifPresent(d -> {
                int xpGain = 15;
                if (dead instanceof DemonEntity) {
                    xpGain = 38; d.addCelestialRep(10); d.addCorruption(-2);
                    if (d.questActive) d.questProgress++;
                } else if (dead instanceof AngelEntity a && !a.isHostileAngel()) {
                    xpGain = 42; d.addDemonicRep(16); d.addCorruption(10);
                } else if (dead instanceof ApocalypseBossEntity) {
                    xpGain = 400;
                    if (d.questActive) d.questProgress += 3;
                } else if (d.questActive && dead.getType().getCategory() == MobCategory.MONSTER) {
                    d.questProgress++;
                }
                d.mobsSlain++;
                if (d.addXp(xpGain)) {
                    sp.displayClientMessage(Component.literal("SUBIU PARA NIVEL SOBRENATURAL " + d.level + "! (+1 Ponto de Habilidade)").withStyle(ChatFormatting.AQUA, ChatFormatting.BOLD), false);
                }
                ModNetwork.syncPlayer(sp, d);
            });
        }
    }

    @SubscribeEvent
    public void onRegisterCommands(RegisterCommandsEvent event) {
        event.getDispatcher().register(Commands.literal("apocalipse")
                .requires(s -> s.hasPermission(2))
                .then(Commands.literal("iniciar").executes(ctx -> {
                    MinecraftServer srv = ctx.getSource().getServer();
                    ApocalypseSavedData d = ApocalypseSavedData.get(srv);
                    d.active = true; d.stage = Math.max(1, d.stage); d.startDay = srv.overworld().getDayTime() / 24000L;
                    d.syncAll(srv); playGlobal(srv, ModSounds.APOCALYPSE_HORN.get());
                    ctx.getSource().sendSuccess(() -> Component.literal("Apocalipse iniciado! Selo " + d.stage), true);
                    return 1;
                }))
                .then(Commands.literal("parar").executes(ctx -> {
                    MinecraftServer srv = ctx.getSource().getServer();
                    ApocalypseSavedData d = ApocalypseSavedData.get(srv);
                    d.active = false; d.stage = 0; d.currentEvent = "NONE"; d.eventTicks = 0; d.syncAll(srv);
                    ctx.getSource().sendSuccess(() -> Component.literal("Apocalipse pausado."), true);
                    return 1;
                }))
                .then(Commands.literal("selo").then(Commands.argument("nivel", IntegerArgumentType.integer(1, 7)).executes(ctx -> {
                    int st = IntegerArgumentType.getInteger(ctx, "nivel");
                    MinecraftServer srv = ctx.getSource().getServer();
                    ApocalypseSavedData d = ApocalypseSavedData.get(srv);
                    d.active = true; d.stage = st; d.syncAll(srv); playGlobal(srv, ModSounds.APOCALYPSE_HORN.get());
                    ctx.getSource().sendSuccess(() -> Component.literal("Selo alterado para " + st), true);
                    return 1;
                })))
                .then(Commands.literal("evento").then(Commands.argument("tipo", StringArgumentType.word()).executes(ctx -> {
                    String tipo = StringArgumentType.getString(ctx, "tipo").toUpperCase();
                    MinecraftServer srv = ctx.getSource().getServer();
                    ApocalypseSavedData d = ApocalypseSavedData.get(srv);
                    d.active = true; if (d.stage == 0) d.stage = 1;
                    startWorldEvent(srv, d, tipo, 2400);
                    ctx.getSource().sendSuccess(() -> Component.literal("Evento iniciado: " + tipo), true);
                    return 1;
                })))
                .then(Commands.literal("dimensao").then(Commands.argument("nome", StringArgumentType.word()).executes(ctx -> {
                    ServerPlayer sp = ctx.getSource().getPlayerOrException();
                    String nome = StringArgumentType.getString(ctx, "nome").toLowerCase();
                    var key = nome.equals("celestial") ? ModDimensions.CELESTIAL
                            : nome.equals("infernal") ? ModDimensions.INFERNAL : ModDimensions.APOCALYPSE;
                    ModDimensions.teleportPlayer(sp, key);
                    return 1;
                })))
                .then(Commands.literal("nivel").then(Commands.argument("lvl", IntegerArgumentType.integer(1, 50)).executes(ctx -> {
                    ServerPlayer sp = ctx.getSource().getPlayerOrException();
                    int lvl = IntegerArgumentType.getInteger(ctx, "lvl");
                    sp.getCapability(PlayerDataProvider.CAPABILITY).ifPresent(d -> {
                        d.level = lvl; d.skillPoints += 12; d.maxEnergy = 100.0F + (lvl - 1) * 18.0F; d.energy = d.maxEnergy;
                        ModNetwork.syncPlayer(sp, d);
                    });
                    ctx.getSource().sendSuccess(() -> Component.literal("Nivel Sobrenatural definido para " + lvl), true);
                    return 1;
                })))
                .then(Commands.literal("chefe").then(Commands.argument("nome", StringArgumentType.word()).executes(ctx -> {
                    ServerPlayer sp = ctx.getSource().getPlayerOrException();
                    String n = StringArgumentType.getString(ctx, "nome").toLowerCase();
                    ApocalypseBossEntity.Kind k = switch (n) {
                        case "peste" -> ApocalypseBossEntity.Kind.PESTILENCE;
                        case "fome" -> ApocalypseBossEntity.Kind.FAMINE;
                        case "morte" -> ApocalypseBossEntity.Kind.DEATH;
                        case "rei" -> ApocalypseBossEntity.Kind.HELL_KING;
                        case "imperador" -> ApocalypseBossEntity.Kind.CELESTIAL_EMPEROR;
                        case "caido" -> ApocalypseBossEntity.Kind.SUPREME_FALLEN_ANGEL;
                        case "primordial" -> ApocalypseBossEntity.Kind.PRIMORDIAL_DEMON;
                        case "devorador" -> ApocalypseBossEntity.Kind.WORLD_DEVOURER;
                        case "vazio" -> ApocalypseBossEntity.Kind.VOID_ENTITY;
                        case "arauto" -> ApocalypseBossEntity.Kind.APOCALYPSE_HERALD;
                        default -> ApocalypseBossEntity.Kind.WAR;
                    };
                    ApocalypseBossEntity.spawnBossWithRitual(sp.serverLevel(), sp.blockPosition().offset(6, 1, 6), k);
                    return 1;
                })))
        );
    }

    public static String translateEvent(String ev) {
        return switch (ev) {
            case "BLOOD_MOON" -> "Lua de Sangue";
            case "SOLAR_ECLIPSE" -> "Eclipse Solar";
            case "LUNAR_ECLIPSE" -> "Eclipse Lunar";
            case "FIRE_RAIN" -> "Chuva de Fogo";
            case "METEOR_SHOWER" -> "Chuva de Meteoros";
            case "EARTHQUAKE" -> "Terremoto Apocaliptico";
            case "DEMON_INVASION" -> "Invasao Demoniaca";
            case "CELESTIAL_INVASION" -> "Invasao Celestial";
            case "ANGEL_VS_DEMON_WAR" -> "Guerra: Anjos vs Demonios";
            case "HORSEMAN_ARRIVAL" -> "Chegada de um Cavaleiro";
            default -> "Nenhum";
        };
    }

    private static void broadcast(MinecraftServer srv, String msg, ChatFormatting color) {
        srv.getPlayerList().broadcastSystemMessage(Component.literal(msg).withStyle(color, ChatFormatting.BOLD), false);
    }

    private static void playGlobal(MinecraftServer srv, SoundEvent sound) {
        for (ServerPlayer sp : srv.getPlayerList().getPlayers()) {
            sp.serverLevel().playSound(null, sp.blockPosition(), sound, SoundSource.MASTER, 1.3F, 1.0F);
        }
    }
}
""")

print("mod_3_poderes_itens.py concluido com sucesso!")
