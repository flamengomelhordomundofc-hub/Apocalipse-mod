import os

def write_file(path, content):
    os.makedirs(os.path.dirname(path) or ".", exist_ok=True)
    with open(path, "w", encoding="utf-8", newline="\n") as f:
        f.write(content.lstrip("\n"))

write_file("src/main/java/com/apocalipse/entity/DemonEntity.java", """
package com.apocalipse.entity;

import com.apocalipse.config.ApocalypseConfig;
import com.apocalipse.registry.ModItems;
import com.apocalipse.registry.ModSounds;
import net.minecraft.core.particles.ParticleTypes;
import net.minecraft.server.level.ServerLevel;
import net.minecraft.sounds.SoundEvent;
import net.minecraft.sounds.SoundEvents;
import net.minecraft.world.damagesource.DamageSource;
import net.minecraft.world.effect.MobEffectInstance;
import net.minecraft.world.effect.MobEffects;
import net.minecraft.world.entity.Entity;
import net.minecraft.world.entity.EntityType;
import net.minecraft.world.entity.LivingEntity;
import net.minecraft.world.entity.ai.attributes.AttributeSupplier;
import net.minecraft.world.entity.ai.attributes.Attributes;
import net.minecraft.world.entity.ai.goal.FloatGoal;
import net.minecraft.world.entity.ai.goal.LookAtPlayerGoal;
import net.minecraft.world.entity.ai.goal.MeleeAttackGoal;
import net.minecraft.world.entity.ai.goal.WaterAvoidingRandomStrollGoal;
import net.minecraft.world.entity.ai.goal.target.HurtByTargetGoal;
import net.minecraft.world.entity.ai.goal.target.NearestAttackableTargetGoal;
import net.minecraft.world.entity.monster.Monster;
import net.minecraft.world.entity.player.Player;
import net.minecraft.world.entity.projectile.SmallFireball;
import net.minecraft.world.level.Level;
import net.minecraft.world.phys.Vec3;

public class DemonEntity extends Monster {
    public enum Kind { LESSER, GIANT, FLYING, FIRE, SHADOW, INVISIBLE, GENERAL, PRINCE }

    private int specialCd = 65;

    public DemonEntity(EntityType<? extends Monster> type, Level level) {
        super(type, level);
        Kind k = getKind();
        if (k == Kind.FLYING || k == Kind.FIRE) {
            this.setNoGravity(true);
        }
        this.xpReward = switch (k) {
            case PRINCE -> 65;
            case GENERAL -> 45;
            case GIANT -> 32;
            default -> 14;
        };
    }

    public Kind getKind() {
        EntityType<?> t = this.getType();
        if (t == ModEntities.GIANT_DEMON.get()) return Kind.GIANT;
        if (t == ModEntities.FLYING_DEMON.get()) return Kind.FLYING;
        if (t == ModEntities.FIRE_DEMON.get()) return Kind.FIRE;
        if (t == ModEntities.SHADOW_DEMON.get()) return Kind.SHADOW;
        if (t == ModEntities.INVISIBLE_DEMON.get()) return Kind.INVISIBLE;
        if (t == ModEntities.DEMON_GENERAL.get()) return Kind.GENERAL;
        if (t == ModEntities.HELL_PRINCE.get()) return Kind.PRINCE;
        return Kind.LESSER;
    }

    @Override
    protected void registerGoals() {
        this.goalSelector.addGoal(0, new FloatGoal(this));
        this.goalSelector.addGoal(2, new MeleeAttackGoal(this, 1.25D, true));
        this.goalSelector.addGoal(5, new WaterAvoidingRandomStrollGoal(this, 0.9D));
        this.goalSelector.addGoal(6, new LookAtPlayerGoal(this, Player.class, 16.0F));
        this.targetSelector.addGoal(1, new HurtByTargetGoal(this));
        this.targetSelector.addGoal(2, new NearestAttackableTargetGoal<>(this, Player.class, true));
        this.targetSelector.addGoal(3, new NearestAttackableTargetGoal<>(this, AngelEntity.class, true));
    }

    @Override
    public void aiStep() {
        super.aiStep();
        Kind k = getKind();
        if (level().isClientSide) {
            if (this.tickCount % 5 == 0) {
                var p = (k == Kind.SHADOW || k == Kind.INVISIBLE) ? ParticleTypes.SMOKE
                        : (k == Kind.PRINCE ? ParticleTypes.SOUL_FIRE_FLAME : ParticleTypes.FLAME);
                level().addParticle(p, getRandomX(0.55D), getRandomY(), getRandomZ(0.55D), 0, 0.03, 0);
            }
            return;
        }

        LivingEntity target = getTarget();
        if (k == Kind.FLYING || k == Kind.FIRE) {
            if (target != null) {
                double targetY = target.getY() + (k == Kind.FLYING ? 2.2D : 3.0D);
                double dy = (targetY - this.getY()) * 0.09D;
                Vec3 dir = target.position().subtract(this.position()).normalize().scale(k == Kind.FLYING ? 0.24D : 0.17D);
                this.setDeltaMovement(dir.x, Math.max(-0.22D, Math.min(0.28D, dy)), dir.z);
            } else {
                this.setDeltaMovement(this.getDeltaMovement().scale(0.88D));
            }
        }

        if (k == Kind.INVISIBLE && target != null && this.tickCount % 40 == 0) {
            if (this.distanceToSqr(target) > 12.0D) {
                this.addEffect(new MobEffectInstance(MobEffects.INVISIBILITY, 60, 0, true, false));
            }
        }

        if (specialCd > 0) specialCd--;
        if (target != null && specialCd <= 0 && level() instanceof ServerLevel sl) {
            float mult = ApocalypseConfig.DIFFICULTY_MULTIPLIER.get().floatValue();
            double distSq = this.distanceToSqr(target);

            switch (k) {
                case LESSER -> {
                    if (distSq < 120.0D) {
                        Vec3 dash = target.position().subtract(position()).normalize().scale(0.75D);
                        this.setDeltaMovement(dash.x, 0.28D, dash.z);
                        specialCd = 85;
                    }
                }
                case SHADOW, INVISIBLE -> {
                    if (distSq < 320.0D) {
                        this.addEffect(new MobEffectInstance(MobEffects.INVISIBILITY, 70, 0));
                        Vec3 behind = target.position().subtract(target.getLookAngle().scale(2.2D));
                        this.teleportTo(behind.x, target.getY(), behind.z);
                        sl.sendParticles(ParticleTypes.LARGE_SMOKE, getX(), getY() + 1, getZ(), 24, 0.5, 0.8, 0.5, 0.05);
                        specialCd = 100;
                    }
                }
                case FIRE, FLYING -> {
                    if (distSq > 12.0D && distSq < 480.0D) {
                        Vec3 d = target.getEyePosition().subtract(getEyePosition()).normalize();
                        int count = k == Kind.FIRE ? 1 : 0;
                        for (int i = -count; i <= count; i++) {
                            Vec3 v = d.yRot(i * 0.18F);
                            SmallFireball fb = new SmallFireball(sl, this, v.x, v.y, v.z);
                            fb.setPos(getX() + v.x, getEyeY() - 0.2, getZ() + v.z);
                            sl.addFreshEntity(fb);
                        }
                        specialCd = k == Kind.FIRE ? 65 : 55;
                    }
                }
                case GIANT -> {
                    if (distSq <= 30.0D) {
                        for (LivingEntity e : sl.getEntitiesOfClass(LivingEntity.class, getBoundingBox().inflate(5.5D), en -> en != this && !(en instanceof DemonEntity))) {
                            e.hurt(sl.damageSources().mobAttack(this), 10.0F * mult);
                            e.push((e.getX() - getX()) * 0.65, 0.55, (e.getZ() - getZ()) * 0.65);
                            e.hurtMarked = true;
                        }
                        sl.sendParticles(ParticleTypes.EXPLOSION, getX(), getY() + 0.5, getZ(), 4, 1.2, 0.3, 1.2, 0);
                        specialCd = 95;
                    } else if (distSq < 400.0D) {
                        Vec3 d = target.getEyePosition().subtract(getEyePosition()).normalize();
                        SmallFireball fb = new SmallFireball(sl, this, d.x, d.y, d.z);
                        fb.setPos(getX() + d.x, getEyeY(), getZ() + d.z);
                        sl.addFreshEntity(fb);
                        specialCd = 85;
                    }
                }
                case GENERAL -> {
                    if (sl.getEntitiesOfClass(DemonEntity.class, getBoundingBox().inflate(18.0D)).size() < 4) {
                        DemonEntity minion = ModEntities.LESSER_DEMON.get().create(sl);
                        if (minion != null) {
                            minion.moveTo(getX() + 2, getY(), getZ() + 2);
                            sl.addFreshEntity(minion);
                        }
                    }
                    Vec3 d = target.getEyePosition().subtract(getEyePosition()).normalize();
                    SmallFireball fb = new SmallFireball(sl, this, d.x, d.y, d.z);
                    fb.setPos(getX() + d.x, getEyeY(), getZ() + d.z);
                    sl.addFreshEntity(fb);
                    specialCd = 110;
                }
                case PRINCE -> {
                    for (LivingEntity e : sl.getEntitiesOfClass(LivingEntity.class, getBoundingBox().inflate(7.0D), en -> en != this && !(en instanceof DemonEntity))) {
                        e.hurt(sl.damageSources().onFire(), 11.0F * mult);
                        e.setSecondsOnFire(6);
                        e.addEffect(new MobEffectInstance(MobEffects.WITHER, 80, 1));
                    }
                    sl.sendParticles(ParticleTypes.FLAME, getX(), getY() + 1, getZ(), 60, 2.5, 1.2, 2.5, 0.15);
                    specialCd = 95;
                }
            }
        }
    }

    @Override
    public boolean doHurtTarget(Entity target) {
        boolean hit = super.doHurtTarget(target);
        if (hit && target instanceof LivingEntity le) {
            Kind k = getKind();
            if (k == Kind.LESSER || k == Kind.FIRE || k == Kind.PRINCE) le.setSecondsOnFire(6);
            if (k == Kind.SHADOW || k == Kind.INVISIBLE || k == Kind.PRINCE) {
                le.addEffect(new MobEffectInstance(MobEffects.WITHER, 80, k == Kind.PRINCE ? 1 : 0));
                le.addEffect(new MobEffectInstance(MobEffects.BLINDNESS, 60, 0));
            }
            if (k == Kind.GENERAL) le.addEffect(new MobEffectInstance(MobEffects.WEAKNESS, 100, 0));
        }
        return hit;
    }

    @Override
    protected void dropCustomDeathLoot(DamageSource src, int looting, boolean recentlyHit) {
        super.dropCustomDeathLoot(src, looting, recentlyHit);
        if (this.random.nextFloat() < 0.7F) this.spawnAtLocation(ModItems.INFERNAL_ESSENCE.get());
        Kind k = getKind();
        if (k == Kind.GIANT || k == Kind.GENERAL) {
            if (this.random.nextFloat() < 0.55F) this.spawnAtLocation(ModItems.INFERNAL_INGOT.get());
        }
        if (k == Kind.PRINCE) {
            this.spawnAtLocation(ModItems.INFERNAL_INGOT.get(), 2);
            this.spawnAtLocation(ModItems.CURSED_ARTIFACT.get());
        }
    }

    @Override protected SoundEvent getAmbientSound() { return ModSounds.DEMON_SCREAM.get(); }
    @Override protected SoundEvent getHurtSound(DamageSource s) { return SoundEvents.WITHER_SKELETON_HURT; }
    @Override protected SoundEvent getDeathSound() { return SoundEvents.BLAZE_DEATH; }

    public static AttributeSupplier.Builder createAttributes(double hp, double dmg, double spd, double armor) {
        return Monster.createMonsterAttributes()
                .add(Attributes.MAX_HEALTH, hp)
                .add(Attributes.ATTACK_DAMAGE, dmg)
                .add(Attributes.MOVEMENT_SPEED, spd)
                .add(Attributes.ARMOR, armor)
                .add(Attributes.FOLLOW_RANGE, 40.0D);
    }
}
""")

write_file("src/main/java/com/apocalipse/entity/AngelEntity.java", """
package com.apocalipse.entity;

import com.apocalipse.capability.PlayerDataProvider;
import com.apocalipse.registry.ModItems;
import com.apocalipse.registry.ModSounds;
import net.minecraft.core.particles.ParticleTypes;
import net.minecraft.server.level.ServerLevel;
import net.minecraft.sounds.SoundEvent;
import net.minecraft.sounds.SoundEvents;
import net.minecraft.world.damagesource.DamageSource;
import net.minecraft.world.effect.MobEffectInstance;
import net.minecraft.world.effect.MobEffects;
import net.minecraft.world.entity.Entity;
import net.minecraft.world.entity.EntityType;
import net.minecraft.world.entity.LightningBolt;
import net.minecraft.world.entity.LivingEntity;
import net.minecraft.world.entity.PathfinderMob;
import net.minecraft.world.entity.ai.attributes.AttributeSupplier;
import net.minecraft.world.entity.ai.attributes.Attributes;
import net.minecraft.world.entity.ai.goal.FloatGoal;
import net.minecraft.world.entity.ai.goal.LookAtPlayerGoal;
import net.minecraft.world.entity.ai.goal.MeleeAttackGoal;
import net.minecraft.world.entity.ai.goal.WaterAvoidingRandomStrollGoal;
import net.minecraft.world.entity.ai.goal.target.HurtByTargetGoal;
import net.minecraft.world.entity.ai.goal.target.NearestAttackableTargetGoal;
import net.minecraft.world.entity.monster.Monster;
import net.minecraft.world.entity.player.Player;
import net.minecraft.world.level.Level;
import net.minecraft.world.phys.Vec3;

public class AngelEntity extends PathfinderMob {
    public enum Kind { COMMON, WARRIOR, ARCHANGEL, SERAPHIM, CHERUB, GUARDIAN, FALLEN, CORRUPTED }

    private int abilityCd = 75;

    public AngelEntity(EntityType<? extends PathfinderMob> type, Level level) {
        super(type, level);
        Kind k = getKind();
        if (k == Kind.CHERUB || k == Kind.SERAPHIM) {
            this.setNoGravity(true);
        }
        this.xpReward = (k == Kind.SERAPHIM || k == Kind.ARCHANGEL) ? 45 : 18;
    }

    public Kind getKind() {
        EntityType<?> t = this.getType();
        if (t == ModEntities.WARRIOR_ANGEL.get()) return Kind.WARRIOR;
        if (t == ModEntities.ARCHANGEL.get()) return Kind.ARCHANGEL;
        if (t == ModEntities.SERAPHIM.get()) return Kind.SERAPHIM;
        if (t == ModEntities.CHERUB.get()) return Kind.CHERUB;
        if (t == ModEntities.GUARDIAN_ANGEL.get()) return Kind.GUARDIAN;
        if (t == ModEntities.FALLEN_ANGEL.get()) return Kind.FALLEN;
        if (t == ModEntities.CORRUPTED_ANGEL.get()) return Kind.CORRUPTED;
        return Kind.COMMON;
    }

    public boolean isHostileAngel() {
        Kind k = getKind();
        return k == Kind.FALLEN || k == Kind.CORRUPTED;
    }

    @Override
    protected void registerGoals() {
        this.goalSelector.addGoal(0, new FloatGoal(this));
        this.goalSelector.addGoal(2, new MeleeAttackGoal(this, 1.25D, true));
        this.goalSelector.addGoal(5, new WaterAvoidingRandomStrollGoal(this, 0.9D));
        this.goalSelector.addGoal(6, new LookAtPlayerGoal(this, Player.class, 14.0F));

        this.targetSelector.addGoal(1, new HurtByTargetGoal(this));
        this.targetSelector.addGoal(2, new NearestAttackableTargetGoal<>(this, DemonEntity.class, true, e -> !isHostileAngel()));
        this.targetSelector.addGoal(3, new NearestAttackableTargetGoal<>(this, Monster.class, true, e -> !isHostileAngel()));
        this.targetSelector.addGoal(2, new NearestAttackableTargetGoal<>(this, Player.class, true, p -> {
            if (isHostileAngel()) return true;
            if (getKind() == Kind.COMMON || getKind() == Kind.GUARDIAN) return false;
            return p.getCapability(PlayerDataProvider.CAPABILITY).map(d -> d.corruption >= 60).orElse(false);
        }));
    }

    @Override
    public void aiStep() {
        super.aiStep();
        Kind k = getKind();
        if (level().isClientSide) {
            if (this.tickCount % 6 == 0) {
                var p = isHostileAngel() ? ParticleTypes.SOUL_FIRE_FLAME : ParticleTypes.END_ROD;
                level().addParticle(p, getRandomX(0.5D), getRandomY(), getRandomZ(0.5D), 0, 0.03, 0);
            }
            return;
        }

        LivingEntity target = getTarget();
        if (k == Kind.CHERUB || k == Kind.SERAPHIM) {
            if (target != null) {
                double dy = (target.getY() + 2.4D - getY()) * 0.08D;
                Vec3 dir = target.position().subtract(position()).normalize().scale(0.2D);
                this.setDeltaMovement(dir.x, Math.max(-0.2D, Math.min(0.25D, dy)), dir.z);
            } else {
                this.setDeltaMovement(this.getDeltaMovement().scale(0.88D));
            }
        }

        if (abilityCd > 0) abilityCd--;
        if (abilityCd <= 0 && level() instanceof ServerLevel sl) {
            if (!isHostileAngel()) {
                for (Player p : sl.getEntitiesOfClass(Player.class, getBoundingBox().inflate(10.0D))) {
                    boolean pure = p.getCapability(PlayerDataProvider.CAPABILITY).map(d -> d.corruption < 50).orElse(true);
                    if (pure) {
                        if (k == Kind.COMMON || k == Kind.SERAPHIM) {
                            if (p.getHealth() < p.getMaxHealth()) p.heal(k == Kind.SERAPHIM ? 6.0F : 3.0F);
                        }
                        if (k == Kind.GUARDIAN || k == Kind.ARCHANGEL) {
                            p.addEffect(new MobEffectInstance(MobEffects.DAMAGE_RESISTANCE, 120, 0, true, false));
                            p.addEffect(new MobEffectInstance(MobEffects.ABSORPTION, 120, 0, true, false));
                        }
                    }
                }
            }

            if (target != null && distanceToSqr(target) < 320.0D) {
                switch (k) {
                    case ARCHANGEL, FALLEN -> {
                        LightningBolt bolt = EntityType.LIGHTNING_BOLT.create(sl);
                        if (bolt != null) { bolt.moveTo(target.getX(), target.getY(), target.getZ()); sl.addFreshEntity(bolt); }
                        abilityCd = 115;
                    }
                    case SERAPHIM, CHERUB -> {
                        target.hurt(sl.damageSources().magic(), k == Kind.SERAPHIM ? 12.0F : 7.0F);
                        sl.sendParticles(ParticleTypes.END_ROD, target.getX(), target.getY() + 1, target.getZ(), 24, 0.5, 0.8, 0.5, 0.08);
                        abilityCd = 75;
                    }
                    case CORRUPTED -> {
                        Vec3 behind = target.position().subtract(target.getLookAngle().scale(2.0D));
                        this.teleportTo(behind.x, target.getY(), behind.z);
                        target.hurt(sl.damageSources().wither(), 9.0F);
                        this.heal(5.0F);
                        sl.sendParticles(ParticleTypes.SOUL_FIRE_FLAME, getX(), getY() + 1, getZ(), 25, 0.6, 0.8, 0.6, 0.06);
                        abilityCd = 95;
                    }
                    case WARRIOR -> {
                        Vec3 dash = target.position().subtract(position()).normalize().scale(0.7D);
                        this.setDeltaMovement(dash.x, 0.25D, dash.z);
                        abilityCd = 85;
                    }
                    default -> abilityCd = 100;
                }
            } else {
                abilityCd = 80;
            }
        }
    }

    @Override
    public boolean doHurtTarget(Entity target) {
        boolean hit = super.doHurtTarget(target);
        if (hit && target instanceof LivingEntity le && isHostileAngel()) {
            le.addEffect(new MobEffectInstance(MobEffects.WITHER, 80, 0));
        }
        return hit;
    }

    @Override
    protected void dropCustomDeathLoot(DamageSource src, int looting, boolean recentlyHit) {
        super.dropCustomDeathLoot(src, looting, recentlyHit);
        if (this.random.nextFloat() < 0.75F) this.spawnAtLocation(ModItems.CELESTIAL_FRAGMENT.get());
        Kind k = getKind();
        if (k == Kind.ARCHANGEL || k == Kind.SERAPHIM) {
            this.spawnAtLocation(ModItems.CELESTIAL_INGOT.get(), 1 + this.random.nextInt(2));
        }
        if (k == Kind.FALLEN || k == Kind.CORRUPTED) {
            if (this.random.nextFloat() < 0.45F) this.spawnAtLocation(ModItems.CURSED_ARTIFACT.get());
        }
    }

    @Override protected SoundEvent getAmbientSound() { return ModSounds.ANGEL_CHANT.get(); }
    @Override protected SoundEvent getHurtSound(DamageSource s) { return SoundEvents.IRON_GOLEM_HURT; }
    @Override protected SoundEvent getDeathSound() { return SoundEvents.BEACON_DEACTIVATE; }

    public static AttributeSupplier.Builder createAttributes(double hp, double dmg, double spd, double armor) {
        return PathfinderMob.createMobAttributes()
                .add(Attributes.MAX_HEALTH, hp)
                .add(Attributes.ATTACK_DAMAGE, dmg)
                .add(Attributes.MOVEMENT_SPEED, spd)
                .add(Attributes.ARMOR, armor)
                .add(Attributes.FOLLOW_RANGE, 40.0D);
    }
}
""")

write_file("src/main/java/com/apocalipse/entity/ApocalypseBossEntity.java", """
package com.apocalipse.entity;

import com.apocalipse.config.ApocalypseConfig;
import com.apocalipse.registry.ModItems;
import com.apocalipse.registry.ModSounds;
import com.apocalipse.world.ApocalypseSavedData;
import net.minecraft.ChatFormatting;
import net.minecraft.core.BlockPos;
import net.minecraft.core.particles.ParticleTypes;
import net.minecraft.network.chat.Component;
import net.minecraft.server.level.ServerBossEvent;
import net.minecraft.server.level.ServerLevel;
import net.minecraft.server.level.ServerPlayer;
import net.minecraft.sounds.SoundEvent;
import net.minecraft.sounds.SoundEvents;
import net.minecraft.sounds.SoundSource;
import net.minecraft.world.BossEvent;
import net.minecraft.world.damagesource.DamageSource;
import net.minecraft.world.effect.MobEffectInstance;
import net.minecraft.world.effect.MobEffects;
import net.minecraft.world.entity.Entity;
import net.minecraft.world.entity.EntityType;
import net.minecraft.world.entity.LightningBolt;
import net.minecraft.world.entity.LivingEntity;
import net.minecraft.world.entity.ai.attributes.AttributeSupplier;
import net.minecraft.world.entity.ai.attributes.Attributes;
import net.minecraft.world.entity.ai.goal.FloatGoal;
import net.minecraft.world.entity.ai.goal.LookAtPlayerGoal;
import net.minecraft.world.entity.ai.goal.MeleeAttackGoal;
import net.minecraft.world.entity.ai.goal.WaterAvoidingRandomStrollGoal;
import net.minecraft.world.entity.ai.goal.target.HurtByTargetGoal;
import net.minecraft.world.entity.ai.goal.target.NearestAttackableTargetGoal;
import net.minecraft.world.entity.monster.Monster;
import net.minecraft.world.entity.player.Player;
import net.minecraft.world.entity.projectile.SmallFireball;
import net.minecraft.world.level.Level;
import net.minecraft.world.phys.Vec3;

public class ApocalypseBossEntity extends Monster {
    public enum Kind {
        WAR("Cavaleiro da Guerra", BossEvent.BossBarColor.RED),
        PESTILENCE("Cavaleiro da Peste", BossEvent.BossBarColor.GREEN),
        FAMINE("Cavaleiro da Fome", BossEvent.BossBarColor.YELLOW),
        DEATH("Cavaleiro da Morte", BossEvent.BossBarColor.PURPLE),
        HELL_KING("Rei do Inferno", BossEvent.BossBarColor.RED),
        CELESTIAL_EMPEROR("Imperador Celestial", BossEvent.BossBarColor.WHITE),
        SUPREME_FALLEN_ANGEL("Anjo Caido Supremo", BossEvent.BossBarColor.PINK),
        PRIMORDIAL_DEMON("Demonio Primordial", BossEvent.BossBarColor.RED),
        WORLD_DEVOURER("Devorador de Mundos", BossEvent.BossBarColor.PURPLE),
        VOID_ENTITY("Entidade do Vazio", BossEvent.BossBarColor.BLUE),
        APOCALYPSE_HERALD("Arauto do Apocalipse", BossEvent.BossBarColor.YELLOW);

        public final String title;
        public final BossEvent.BossBarColor color;
        Kind(String title, BossEvent.BossBarColor color) { this.title = title; this.color = color; }
    }

    private final ServerBossEvent bossEvent;
    private int phase = 1;
    private int attackCd = 65;

    public ApocalypseBossEntity(EntityType<? extends Monster> type, Level level) {
        super(type, level);
        Kind k = getKind();
        this.bossEvent = new ServerBossEvent(Component.literal(k.title).withStyle(ChatFormatting.BOLD), k.color, BossEvent.BossBarOverlay.NOTCHED_10);
        this.xpReward = isHorseman(k) ? 320 : 650;
        this.setPersistenceRequired();
    }

    public static boolean isHorseman(Kind k) {
        return k == Kind.WAR || k == Kind.PESTILENCE || k == Kind.FAMINE || k == Kind.DEATH;
    }

    public Kind getKind() {
        EntityType<?> t = this.getType();
        if (t == ModEntities.PESTILENCE_HORSEMAN.get()) return Kind.PESTILENCE;
        if (t == ModEntities.FAMINE_HORSEMAN.get()) return Kind.FAMINE;
        if (t == ModEntities.DEATH_HORSEMAN.get()) return Kind.DEATH;
        if (t == ModEntities.HELL_KING.get()) return Kind.HELL_KING;
        if (t == ModEntities.CELESTIAL_EMPEROR.get()) return Kind.CELESTIAL_EMPEROR;
        if (t == ModEntities.SUPREME_FALLEN_ANGEL.get()) return Kind.SUPREME_FALLEN_ANGEL;
        if (t == ModEntities.PRIMORDIAL_DEMON.get()) return Kind.PRIMORDIAL_DEMON;
        if (t == ModEntities.WORLD_DEVOURER.get()) return Kind.WORLD_DEVOURER;
        if (t == ModEntities.VOID_ENTITY.get()) return Kind.VOID_ENTITY;
        if (t == ModEntities.APOCALYPSE_HERALD.get()) return Kind.APOCALYPSE_HERALD;
        return Kind.WAR;
    }

    public static void spawnBossWithRitual(ServerLevel sl, BlockPos pos, Kind kind) {
        EntityType<ApocalypseBossEntity> type = switch (kind) {
            case WAR -> ModEntities.WAR_HORSEMAN.get();
            case PESTILENCE -> ModEntities.PESTILENCE_HORSEMAN.get();
            case FAMINE -> ModEntities.FAMINE_HORSEMAN.get();
            case DEATH -> ModEntities.DEATH_HORSEMAN.get();
            case HELL_KING -> ModEntities.HELL_KING.get();
            case CELESTIAL_EMPEROR -> ModEntities.CELESTIAL_EMPEROR.get();
            case SUPREME_FALLEN_ANGEL -> ModEntities.SUPREME_FALLEN_ANGEL.get();
            case PRIMORDIAL_DEMON -> ModEntities.PRIMORDIAL_DEMON.get();
            case WORLD_DEVOURER -> ModEntities.WORLD_DEVOURER.get();
            case VOID_ENTITY -> ModEntities.VOID_ENTITY.get();
            case APOCALYPSE_HERALD -> ModEntities.APOCALYPSE_HERALD.get();
        };
        ApocalypseBossEntity boss = type.create(sl);
        if (boss != null) {
            boss.moveTo(pos.getX() + 0.5, pos.getY() + 0.5, pos.getZ() + 0.5, 0, 0);
            sl.addFreshEntity(boss);
            LightningBolt bolt = EntityType.LIGHTNING_BOLT.create(sl);
            if (bolt != null) { bolt.setVisualOnly(true); bolt.moveTo(pos.getX() + 0.5, pos.getY(), pos.getZ() + 0.5); sl.addFreshEntity(bolt); }
            sl.playSound(null, pos, ModSounds.BOSS_ROAR.get(), SoundSource.HOSTILE, 2.0F, 1.0F);
            sl.getServer().getPlayerList().broadcastSystemMessage(
                    Component.literal("UM CHEFE APOCALIPTICO DESPERTOU: " + kind.title.toUpperCase() + "!").withStyle(ChatFormatting.DARK_RED, ChatFormatting.BOLD), false);
        }
    }

    @Override
    protected void registerGoals() {
        this.goalSelector.addGoal(0, new FloatGoal(this));
        this.goalSelector.addGoal(2, new MeleeAttackGoal(this, 1.35D, true));
        this.goalSelector.addGoal(5, new WaterAvoidingRandomStrollGoal(this, 0.9D));
        this.goalSelector.addGoal(6, new LookAtPlayerGoal(this, Player.class, 28.0F));
        this.targetSelector.addGoal(1, new HurtByTargetGoal(this));
        this.targetSelector.addGoal(2, new NearestAttackableTargetGoal<>(this, Player.class, true));
    }

    @Override
    protected void customServerAiStep() {
        super.customServerAiStep();
        this.bossEvent.setProgress(this.getHealth() / this.getMaxHealth());

        float ratio = this.getHealth() / this.getMaxHealth();
        Kind k = getKind();
        ServerLevel sl = (ServerLevel) this.level();

        if (phase == 1 && ratio < 0.60F) {
            phase = 2;
            onPhaseChange(sl, k, 2);
        } else if (phase == 2 && ratio < 0.28F) {
            phase = 3;
            onPhaseChange(sl, k, 3);
        }

        if (attackCd > 0) attackCd--;
        LivingEntity target = getTarget();
        if (target != null && attackCd <= 0) {
            performSpecial(sl, k, target);
            attackCd = phase == 3 ? 52 : (phase == 2 ? 72 : 95);
        }
    }

    private void onPhaseChange(ServerLevel sl, Kind k, int newPhase) {
        sl.playSound(null, blockPosition(), ModSounds.BOSS_ROAR.get(), SoundSource.HOSTILE, 2.0F, 0.8F);
        this.addEffect(new MobEffectInstance(MobEffects.DAMAGE_BOOST, 500, newPhase - 1));
        this.addEffect(new MobEffectInstance(MobEffects.MOVEMENT_SPEED, 500, 1));
        sl.sendParticles(ParticleTypes.EXPLOSION_EMITTER, getX(), getY() + 1.5, getZ(), 2, 1.2, 1.0, 1.2, 0);
        for (Player p : sl.getEntitiesOfClass(Player.class, getBoundingBox().inflate(36.0D))) {
            p.displayClientMessage(Component.literal(k.title + " despertou a FASE " + newPhase + "!").withStyle(ChatFormatting.RED, ChatFormatting.BOLD), false);
        }
    }

    private void performSpecial(ServerLevel sl, Kind k, LivingEntity target) {
        float mult = ApocalypseConfig.DIFFICULTY_MULTIPLIER.get().floatValue();
        Vec3 dir = target.getEyePosition().subtract(getEyePosition()).normalize();

        switch (k) {
            case WAR -> {
                for (int i = -1; i <= 1; i++) {
                    Vec3 v = dir.yRot(i * 0.2F);
                    SmallFireball fb = new SmallFireball(sl, this, v.x, v.y, v.z);
                    fb.setPos(getX() + v.x, getEyeY(), getZ() + v.z);
                    sl.addFreshEntity(fb);
                }
                this.setDeltaMovement(dir.x * 1.25D, 0.35D, dir.z * 1.25D);
            }
            case PESTILENCE -> {
                for (Player p : sl.getEntitiesOfClass(Player.class, getBoundingBox().inflate(11.0D))) {
                    p.addEffect(new MobEffectInstance(MobEffects.POISON, 180, 1));
                    p.addEffect(new MobEffectInstance(MobEffects.CONFUSION, 140, 0));
                    p.addEffect(new MobEffectInstance(MobEffects.WEAKNESS, 140, 1));
                    p.hurt(sl.damageSources().magic(), 7.0F * mult);
                }
                sl.sendParticles(ParticleTypes.SNEEZE, getX(), getY() + 1, getZ(), 60, 4.5, 1.2, 4.5, 0.05);
            }
            case FAMINE -> {
                for (Player p : sl.getEntitiesOfClass(Player.class, getBoundingBox().inflate(12.0D))) {
                    p.addEffect(new MobEffectInstance(MobEffects.HUNGER, 220, 3));
                    p.addEffect(new MobEffectInstance(MobEffects.MOVEMENT_SLOWDOWN, 120, 1));
                    p.hurt(sl.damageSources().starve(), 8.0F * mult);
                    this.heal(12.0F);
                }
                sl.sendParticles(ParticleTypes.ASH, getX(), getY() + 1, getZ(), 70, 5.0, 1.5, 5.0, 0.04);
            }
            case DEATH -> {
                for (Player p : sl.getEntitiesOfClass(Player.class, getBoundingBox().inflate(12.0D))) {
                    p.addEffect(new MobEffectInstance(MobEffects.WITHER, 140, 2));
                    p.addEffect(new MobEffectInstance(MobEffects.DARKNESS, 120, 0));
                    p.hurt(sl.damageSources().wither(), 10.0F * mult);
                }
                Vec3 behind = target.position().subtract(target.getLookAngle().scale(2.5D));
                this.teleportTo(behind.x, target.getY(), behind.z);
                sl.sendParticles(ParticleTypes.SOUL, getX(), getY() + 1, getZ(), 50, 2.2, 1.5, 2.2, 0.08);
            }
            case HELL_KING -> {
                for (int i = -2; i <= 2; i++) {
                    Vec3 v = dir.yRot(i * 0.22F);
                    SmallFireball fb = new SmallFireball(sl, this, v.x, v.y, v.z);
                    fb.setPos(getX() + v.x, getEyeY(), getZ() + v.z);
                    sl.addFreshEntity(fb);
                }
                if (phase >= 2 && sl.getEntitiesOfClass(DemonEntity.class, getBoundingBox().inflate(24.0D)).size() < 4) {
                    DemonEntity d = ModEntities.FIRE_DEMON.get().create(sl);
                    if (d != null) { d.moveTo(getX() + 3, getY() + 2, getZ() + 3); sl.addFreshEntity(d); }
                }
            }
            case CELESTIAL_EMPEROR -> {
                LightningBolt bolt = EntityType.LIGHTNING_BOLT.create(sl);
                if (bolt != null) { bolt.moveTo(target.getX(), target.getY(), target.getZ()); sl.addFreshEntity(bolt); }
                for (Player p : sl.getEntitiesOfClass(Player.class, getBoundingBox().inflate(11.0D))) {
                    p.hurt(sl.damageSources().magic(), 11.0F * mult);
                }
                sl.sendParticles(ParticleTypes.END_ROD, getX(), getY() + 2, getZ(), 75, 4.5, 2.0, 4.5, 0.15);
            }
            case SUPREME_FALLEN_ANGEL -> {
                LightningBolt bolt = EntityType.LIGHTNING_BOLT.create(sl);
                if (bolt != null) { bolt.moveTo(target.getX(), target.getY(), target.getZ()); sl.addFreshEntity(bolt); }
                Vec3 blink = target.position().subtract(target.getLookAngle().scale(3.0D));
                this.teleportTo(blink.x, target.getY(), blink.z);
                if (phase >= 2 && sl.getEntitiesOfClass(AngelEntity.class, getBoundingBox().inflate(22.0D)).size() < 3) {
                    AngelEntity f = ModEntities.FALLEN_ANGEL.get().create(sl);
                    if (f != null) { f.moveTo(getX() + 2, getY() + 1, getZ() - 2); sl.addFreshEntity(f); }
                }
            }
            case PRIMORDIAL_DEMON -> {
                sl.playSound(null, blockPosition(), ModSounds.EARTHQUAKE_RUMBLE.get(), SoundSource.HOSTILE, 1.8F, 0.7F);
                for (Player p : sl.getEntitiesOfClass(Player.class, getBoundingBox().inflate(14.0D))) {
                    p.hurt(sl.damageSources().onFire(), 13.0F * mult);
                    p.setSecondsOnFire(8);
                    p.push((p.getX() - getX()) * 0.6, 0.7, (p.getZ() - getZ()) * 0.6);
                    p.hurtMarked = true;
                }
                sl.sendParticles(ParticleTypes.LAVA, getX(), getY() + 1, getZ(), 60, 5.0, 1.5, 5.0, 0.1);
            }
            case WORLD_DEVOURER -> {
                for (Player p : sl.getEntitiesOfClass(Player.class, getBoundingBox().inflate(18.0D))) {
                    Vec3 pull = position().subtract(p.position()).normalize().scale(0.75D);
                    p.push(pull.x, 0.3D, pull.z);
                    p.hurtMarked = true;
                    p.hurt(sl.damageSources().wither(), 12.0F * mult);
                    p.addEffect(new MobEffectInstance(MobEffects.WITHER, 120, 1));
                }
                sl.sendParticles(ParticleTypes.DRAGON_BREATH, getX(), getY() + 2, getZ(), 90, 5.0, 2.5, 5.0, 0.12);
            }
            case VOID_ENTITY -> {
                this.addEffect(new MobEffectInstance(MobEffects.INVISIBILITY, 60, 0));
                Vec3 blink = target.position().add((random.nextDouble() - 0.5) * 10, 0, (random.nextDouble() - 0.5) * 10);
                this.teleportTo(blink.x, target.getY(), blink.z);
                for (Player p : sl.getEntitiesOfClass(Player.class, getBoundingBox().inflate(12.0D))) {
                    p.addEffect(new MobEffectInstance(MobEffects.BLINDNESS, 100, 0));
                    p.addEffect(new MobEffectInstance(MobEffects.LEVITATION, 50, 0));
                    p.hurt(sl.damageSources().magic(), 10.0F * mult);
                }
                sl.sendParticles(ParticleTypes.PORTAL, getX(), getY() + 1.5, getZ(), 70, 3.0, 2.0, 3.0, 0.2);
            }
            case APOCALYPSE_HERALD -> {
                sl.playSound(null, blockPosition(), ModSounds.APOCALYPSE_HORN.get(), SoundSource.HOSTILE, 2.0F, 0.9F);
                LightningBolt bolt = EntityType.LIGHTNING_BOLT.create(sl);
                if (bolt != null) { bolt.moveTo(target.getX(), target.getY(), target.getZ()); sl.addFreshEntity(bolt); }
                if (sl.getEntitiesOfClass(DemonEntity.class, getBoundingBox().inflate(24.0D)).size() < 4) {
                    DemonEntity d = ModEntities.SHADOW_DEMON.get().create(sl);
                    if (d != null) { d.moveTo(getX() + 3, getY(), getZ()); sl.addFreshEntity(d); }
                }
            }
        }
    }

    @Override
    public boolean doHurtTarget(Entity target) {
        boolean hit = super.doHurtTarget(target);
        if (hit && target instanceof LivingEntity le) {
            switch (getKind()) {
                case WAR, HELL_KING, PRIMORDIAL_DEMON -> le.setSecondsOnFire(8);
                case PESTILENCE -> le.addEffect(new MobEffectInstance(MobEffects.POISON, 140, 1));
                case FAMINE -> le.addEffect(new MobEffectInstance(MobEffects.HUNGER, 160, 2));
                case DEATH, WORLD_DEVOURER -> le.addEffect(new MobEffectInstance(MobEffects.WITHER, 140, 2));
                case CELESTIAL_EMPEROR, APOCALYPSE_HERALD -> le.addEffect(new MobEffectInstance(MobEffects.BLINDNESS, 80, 0));
                case SUPREME_FALLEN_ANGEL, VOID_ENTITY -> le.addEffect(new MobEffectInstance(MobEffects.DARKNESS, 100, 0));
            }
        }
        return hit;
    }

    @Override
    public void die(DamageSource cause) {
        super.die(cause);
        if (!level().isClientSide && level() instanceof ServerLevel sl) {
            ApocalypseSavedData data = ApocalypseSavedData.get(sl.getServer());
            data.bossesDefeated++;
            data.syncAll(sl.getServer());
            sl.getServer().getPlayerList().broadcastSystemMessage(
                    Component.literal(getKind().title + " foi derrotado!").withStyle(ChatFormatting.GOLD, ChatFormatting.BOLD), false);
        }
    }

    @Override
    protected void dropCustomDeathLoot(DamageSource src, int looting, boolean recentlyHit) {
        super.dropCustomDeathLoot(src, looting, recentlyHit);
        this.spawnAtLocation(ModItems.APOCALYPSE_CRYSTAL.get(), 4);
        switch (getKind()) {
            case WAR -> this.spawnAtLocation(ModItems.WAR_SWORD.get());
            case PESTILENCE -> this.spawnAtLocation(ModItems.PESTILENCE_BOW.get());
            case FAMINE -> this.spawnAtLocation(ModItems.FAMINE_SCYTHE.get());
            case DEATH -> this.spawnAtLocation(ModItems.DEATH_SCYTHE.get());
            case HELL_KING -> { this.spawnAtLocation(ModItems.HELL_KING_BLADE.get()); this.spawnAtLocation(ModItems.INFERNAL_INGOT.get(), 4); }
            case CELESTIAL_EMPEROR -> { this.spawnAtLocation(ModItems.CELESTIAL_EMPEROR_SPEAR.get()); this.spawnAtLocation(ModItems.CELESTIAL_INGOT.get(), 4); }
            case SUPREME_FALLEN_ANGEL -> this.spawnAtLocation(ModItems.FALLEN_SWORD.get());
            case PRIMORDIAL_DEMON -> this.spawnAtLocation(ModItems.PRIMORDIAL_GREATSWORD.get());
            case WORLD_DEVOURER -> this.spawnAtLocation(ModItems.WORLD_DEVOURER_RELIC.get());
            case VOID_ENTITY -> this.spawnAtLocation(ModItems.VOID_SCYTHE.get());
            case APOCALYPSE_HERALD -> this.spawnAtLocation(ModItems.APOCALYPSE_STAFF.get());
        }
    }

    @Override public void startSeenByPlayer(ServerPlayer sp) { super.startSeenByPlayer(sp); this.bossEvent.addPlayer(sp); }
    @Override public void stopSeenByPlayer(ServerPlayer sp) { super.stopSeenByPlayer(sp); this.bossEvent.removePlayer(sp); }
    @Override protected SoundEvent getAmbientSound() { return ModSounds.BOSS_ROAR.get(); }
    @Override protected SoundEvent getHurtSound(DamageSource s) { return SoundEvents.WITHER_HURT; }
    @Override protected SoundEvent getDeathSound() { return SoundEvents.WITHER_DEATH; }

    public static AttributeSupplier.Builder createAttributes(double hp, double dmg, double spd, double armor) {
        return Monster.createMonsterAttributes()
                .add(Attributes.MAX_HEALTH, hp)
                .add(Attributes.ATTACK_DAMAGE, dmg)
                .add(Attributes.MOVEMENT_SPEED, spd)
                .add(Attributes.ARMOR, armor)
                .add(Attributes.KNOCKBACK_RESISTANCE, 0.9D)
                .add(Attributes.FOLLOW_RANGE, 54.0D);
    }
}
""")

write_file("src/main/java/com/apocalipse/entity/ApocalypseNpcEntity.java", """
package com.apocalipse.entity;

import com.apocalipse.capability.PlayerDataProvider;
import com.apocalipse.network.ModNetwork;
import com.apocalipse.registry.ModItems;
import net.minecraft.ChatFormatting;
import net.minecraft.nbt.CompoundTag;
import net.minecraft.network.chat.Component;
import net.minecraft.server.level.ServerLevel;
import net.minecraft.server.level.ServerPlayer;
import net.minecraft.sounds.SoundEvents;
import net.minecraft.sounds.SoundSource;
import net.minecraft.world.InteractionHand;
import net.minecraft.world.InteractionResult;
import net.minecraft.world.damagesource.DamageSource;
import net.minecraft.world.entity.EntityType;
import net.minecraft.world.entity.LivingEntity;
import net.minecraft.world.entity.PathfinderMob;
import net.minecraft.world.entity.ai.attributes.AttributeSupplier;
import net.minecraft.world.entity.ai.attributes.Attributes;
import net.minecraft.world.entity.ai.goal.FloatGoal;
import net.minecraft.world.entity.ai.goal.LookAtPlayerGoal;
import net.minecraft.world.entity.ai.goal.MeleeAttackGoal;
import net.minecraft.world.entity.ai.goal.WaterAvoidingRandomStrollGoal;
import net.minecraft.world.entity.ai.goal.target.HurtByTargetGoal;
import net.minecraft.world.entity.ai.goal.target.NearestAttackableTargetGoal;
import net.minecraft.world.entity.monster.Monster;
import net.minecraft.world.entity.player.Player;
import net.minecraft.world.entity.projectile.SmallFireball;
import net.minecraft.world.item.ItemStack;
import net.minecraft.world.item.Items;
import net.minecraft.world.level.Level;
import net.minecraft.world.phys.Vec3;

import java.util.UUID;

public class ApocalypseNpcEntity extends PathfinderMob {
    public enum Kind { SURVIVOR, DEMON_HUNTER, PRIEST, CULTIST }

    private UUID followOwner = null;
    private int castCd = 70;

    public ApocalypseNpcEntity(EntityType<? extends PathfinderMob> type, Level level) {
        super(type, level);
        this.xpReward = 18;
    }

    public Kind getKind() {
        EntityType<?> t = this.getType();
        if (t == ModEntities.DEMON_HUNTER_NPC.get()) return Kind.DEMON_HUNTER;
        if (t == ModEntities.PRIEST_NPC.get()) return Kind.PRIEST;
        if (t == ModEntities.CULTIST_NPC.get()) return Kind.CULTIST;
        return Kind.SURVIVOR;
    }

    @Override
    protected void registerGoals() {
        this.goalSelector.addGoal(0, new FloatGoal(this));
        this.goalSelector.addGoal(2, new MeleeAttackGoal(this, 1.2D, true));
        this.goalSelector.addGoal(5, new WaterAvoidingRandomStrollGoal(this, 0.85D));
        this.goalSelector.addGoal(6, new LookAtPlayerGoal(this, Player.class, 12.0F));
        this.targetSelector.addGoal(1, new HurtByTargetGoal(this));
        this.targetSelector.addGoal(2, new NearestAttackableTargetGoal<>(this, DemonEntity.class, true, e -> getKind() != Kind.CULTIST));
        this.targetSelector.addGoal(3, new NearestAttackableTargetGoal<>(this, Monster.class, true, e -> getKind() == Kind.DEMON_HUNTER || getKind() == Kind.SURVIVOR));
        this.targetSelector.addGoal(2, new NearestAttackableTargetGoal<>(this, Player.class, true, p -> getKind() == Kind.CULTIST));
    }

    @Override
    public void aiStep() {
        super.aiStep();
        if (level().isClientSide || !(level() instanceof ServerLevel sl)) return;

        Kind k = getKind();
        if (k == Kind.DEMON_HUNTER && followOwner != null && this.tickCount % 15 == 0) {
            Player owner = sl.getPlayerByUUID(followOwner);
            if (owner != null && owner.isAlive()) {
                double d2 = this.distanceToSqr(owner);
                if (d2 > 450.0D) {
                    this.teleportTo(owner.getX() + 1.5D, owner.getY(), owner.getZ() + 1.5D);
                } else if (d2 > 20.0D && getTarget() == null) {
                    this.getNavigation().moveTo(owner, 1.25D);
                }
            }
        }

        if (k == Kind.CULTIST) {
            if (castCd > 0) castCd--;
            LivingEntity target = getTarget();
            if (target != null && castCd <= 0 && distanceToSqr(target) > 16.0D && distanceToSqr(target) < 350.0D) {
                Vec3 dir = target.getEyePosition().subtract(getEyePosition()).normalize();
                SmallFireball fb = new SmallFireball(sl, this, dir.x, dir.y, dir.z);
                fb.setPos(getX() + dir.x, getEyeY() - 0.1, getZ() + dir.z);
                sl.addFreshEntity(fb);
                castCd = 85;
            }
        }
    }

    @Override
    protected InteractionResult mobInteract(Player player, InteractionHand hand) {
        if (hand != InteractionHand.MAIN_HAND || getKind() == Kind.CULTIST) return super.mobInteract(player, hand);
        if (!level().isClientSide && player instanceof ServerPlayer sp) {
            Kind k = getKind();
            ItemStack held = sp.getMainHandItem();

            if (k == Kind.DEMON_HUNTER) {
                if (followOwner != null && followOwner.equals(sp.getUUID())) {
                    followOwner = null;
                    sp.displayClientMessage(Component.literal("[Cacador de Demonios] Aguardarei aqui e vigiarei a area.").withStyle(ChatFormatting.YELLOW), false);
                } else {
                    followOwner = sp.getUUID();
                    this.setPersistenceRequired();
                    sp.displayClientMessage(Component.literal("[Cacador de Demonios] Estou com voce! Vou te acompanhar e caçar cada demonio!").withStyle(ChatFormatting.AQUA), false);
                }
                return InteractionResult.SUCCESS;
            }

            if (k == Kind.PRIEST) {
                if (held.is(ModItems.CELESTIAL_FRAGMENT.get()) && held.getCount() >= 2) {
                    held.shrink(2);
                    sp.getInventory().add(new ItemStack(ModItems.DIVINE_RELIC.get()));
                    level().playSound(null, blockPosition(), SoundEvents.EXPERIENCE_ORB_PICKUP, SoundSource.NEUTRAL, 1.0F, 1.2F);
                    sp.displayClientMessage(Component.literal("[Sacerdote] Abencoei seus fragmentos em uma Reliquia Divina!").withStyle(ChatFormatting.GOLD), false);
                    return InteractionResult.SUCCESS;
                }
                sp.heal(sp.getMaxHealth());
                sp.getCapability(PlayerDataProvider.CAPABILITY).ifPresent(d -> {
                    d.addCorruption(-50);
                    d.addCelestialRep(10);
                    ModNetwork.syncPlayer(sp, d);
                });
                sp.displayClientMessage(Component.literal("[Sacerdote] Que a luz te restaure! Sua vida foi curada e -50 de Corrupcao removidos. (Traga 2 Fragmentos Celestiais por uma Reliquia)").withStyle(ChatFormatting.GOLD), false);
                return InteractionResult.SUCCESS;
            }

            // SURVIVOR (Missoes & Trocas)
            if (held.is(ModItems.INFERNAL_ESSENCE.get()) && held.getCount() >= 4) {
                held.shrink(4);
                sp.getInventory().add(new ItemStack(ModItems.DIVINE_RELIC.get()));
                sp.getInventory().add(new ItemStack(Items.GOLDEN_APPLE, 2));
                level().playSound(null, blockPosition(), SoundEvents.VILLAGER_YES, SoundSource.NEUTRAL, 1.0F, 1.0F);
                sp.displayClientMessage(Component.literal("[Sobrevivente] Troca feita! Voce recebeu 1 Reliquia Divina e 2 Macas Douradas.").withStyle(ChatFormatting.GREEN), false);
                return InteractionResult.SUCCESS;
            }

            sp.getCapability(PlayerDataProvider.CAPABILITY).ifPresent(d -> {
                if (!d.questActive) {
                    d.questActive = true;
                    d.questProgress = 0;
                    d.questGoal = 5 + d.questsCompleted * 2;
                    sp.displayClientMessage(Component.literal("[Sobrevivente] NOVA MISSAO: Derrote " + d.questGoal + " demonios ou monstros! (Ou segure 4 Essencias Infernais para trocar)").withStyle(ChatFormatting.AQUA), false);
                } else if (d.questProgress >= d.questGoal) {
                    d.questActive = false;
                    d.questsCompleted++;
                    d.addXp(240);
                    d.addCelestialRep(30);
                    sp.getInventory().add(new ItemStack(ModItems.CELESTIAL_INGOT.get(), 2));
                    sp.getInventory().add(new ItemStack(ModItems.APOCALYPSE_CRYSTAL.get(), 1));
                    sp.displayClientMessage(Component.literal("[Sobrevivente] MISSAO CONCLUIDA! +240 XP, 2 Lingotes Celestiais e 1 Cristal do Apocalipse!").withStyle(ChatFormatting.GOLD, ChatFormatting.BOLD), false);
                } else {
                    sp.displayClientMessage(Component.literal("[Sobrevivente] Missao em andamento: " + d.questProgress + "/" + d.questGoal + " criaturas derrotadas.").withStyle(ChatFormatting.YELLOW), false);
                }
                ModNetwork.syncPlayer(sp, d);
            });
        }
        return InteractionResult.sidedSuccess(level().isClientSide);
    }

    @Override
    public void addAdditionalSaveData(CompoundTag tag) {
        super.addAdditionalSaveData(tag);
        if (followOwner != null) tag.putUUID("followOwner", followOwner);
    }

    @Override
    public void readAdditionalSaveData(CompoundTag tag) {
        super.readAdditionalSaveData(tag);
        if (tag.hasUUID("followOwner")) followOwner = tag.getUUID("followOwner");
    }

    @Override
    protected void dropCustomDeathLoot(DamageSource src, int looting, boolean recentlyHit) {
        super.dropCustomDeathLoot(src, looting, recentlyHit);
        if (getKind() == Kind.CULTIST) {
            this.spawnAtLocation(ModItems.CURSED_ARTIFACT.get());
            if (this.random.nextFloat() < 0.4F) this.spawnAtLocation(ModItems.APOCALYPSE_SEAL.get());
        }
    }

    public static AttributeSupplier.Builder createAttributes(double hp, double dmg, double spd, double armor) {
        return PathfinderMob.createMobAttributes()
                .add(Attributes.MAX_HEALTH, hp)
                .add(Attributes.ATTACK_DAMAGE, dmg)
                .add(Attributes.MOVEMENT_SPEED, spd)
                .add(Attributes.ARMOR, armor)
                .add(Attributes.FOLLOW_RANGE, 32.0D);
    }
}
""")

write_file("src/main/java/com/apocalipse/entity/ModEntities.java", """
package com.apocalipse.entity;

import com.apocalipse.ApocalipseMod;
import net.minecraft.world.entity.EntityType;
import net.minecraft.world.entity.MobCategory;
import net.minecraft.world.entity.SpawnPlacements;
import net.minecraft.world.entity.monster.Monster;
import net.minecraft.world.level.levelgen.Heightmap;
import net.minecraftforge.event.entity.EntityAttributeCreationEvent;
import net.minecraftforge.event.entity.SpawnPlacementRegisterEvent;
import net.minecraftforge.registries.DeferredRegister;
import net.minecraftforge.registries.ForgeRegistries;
import net.minecraftforge.registries.RegistryObject;

public class ModEntities {
    public static final DeferredRegister<EntityType<?>> ENTITIES =
            DeferredRegister.create(ForgeRegistries.ENTITY_TYPES, ApocalipseMod.MOD_ID);

    // 8 Demonios
    public static final RegistryObject<EntityType<DemonEntity>> LESSER_DEMON = regDemon("lesser_demon", 0.75F, 2.0F, true);
    public static final RegistryObject<EntityType<DemonEntity>> GIANT_DEMON = regDemon("giant_demon", 1.7F, 4.1F, true);
    public static final RegistryObject<EntityType<DemonEntity>> FLYING_DEMON = regDemon("flying_demon", 0.9F, 2.1F, true);
    public static final RegistryObject<EntityType<DemonEntity>> FIRE_DEMON = regDemon("fire_demon", 0.9F, 2.2F, true);
    public static final RegistryObject<EntityType<DemonEntity>> SHADOW_DEMON = regDemon("shadow_demon", 0.75F, 2.1F, false);
    public static final RegistryObject<EntityType<DemonEntity>> INVISIBLE_DEMON = regDemon("invisible_demon", 0.75F, 2.0F, false);
    public static final RegistryObject<EntityType<DemonEntity>> DEMON_GENERAL = regDemon("demon_general", 1.15F, 2.9F, true);
    public static final RegistryObject<EntityType<DemonEntity>> HELL_PRINCE = regDemon("hell_prince", 1.25F, 3.2F, true);

    // 8 Anjos
    public static final RegistryObject<EntityType<AngelEntity>> COMMON_ANGEL = regAngel("common_angel", MobCategory.CREATURE, 0.7F, 2.0F);
    public static final RegistryObject<EntityType<AngelEntity>> WARRIOR_ANGEL = regAngel("warrior_angel", MobCategory.CREATURE, 0.8F, 2.15F);
    public static final RegistryObject<EntityType<AngelEntity>> ARCHANGEL = regAngel("archangel", MobCategory.CREATURE, 1.0F, 2.6F);
    public static final RegistryObject<EntityType<AngelEntity>> SERAPHIM = regAngel("seraphim", MobCategory.CREATURE, 1.15F, 2.9F);
    public static final RegistryObject<EntityType<AngelEntity>> CHERUB = regAngel("cherub", MobCategory.CREATURE, 0.65F, 1.5F);
    public static final RegistryObject<EntityType<AngelEntity>> GUARDIAN_ANGEL = regAngel("guardian_angel", MobCategory.CREATURE, 0.9F, 2.3F);
    public static final RegistryObject<EntityType<AngelEntity>> FALLEN_ANGEL = regAngel("fallen_angel", MobCategory.MONSTER, 0.85F, 2.2F);
    public static final RegistryObject<EntityType<AngelEntity>> CORRUPTED_ANGEL = regAngel("corrupted_angel", MobCategory.MONSTER, 0.9F, 2.3F);

    // 4 Cavaleiros + 7 Chefes Supremos = 11 Chefes
    public static final RegistryObject<EntityType<ApocalypseBossEntity>> WAR_HORSEMAN = regBoss("war_horseman", 1.3F, 3.0F);
    public static final RegistryObject<EntityType<ApocalypseBossEntity>> PESTILENCE_HORSEMAN = regBoss("pestilence_horseman", 1.3F, 3.0F);
    public static final RegistryObject<EntityType<ApocalypseBossEntity>> FAMINE_HORSEMAN = regBoss("famine_horseman", 1.3F, 3.0F);
    public static final RegistryObject<EntityType<ApocalypseBossEntity>> DEATH_HORSEMAN = regBoss("death_horseman", 1.3F, 3.1F);
    public static final RegistryObject<EntityType<ApocalypseBossEntity>> HELL_KING = regBoss("hell_king", 1.7F, 4.3F);
    public static final RegistryObject<EntityType<ApocalypseBossEntity>> CELESTIAL_EMPEROR = regBoss("celestial_emperor", 1.6F, 4.1F);
    public static final RegistryObject<EntityType<ApocalypseBossEntity>> SUPREME_FALLEN_ANGEL = regBoss("supreme_fallen_angel", 1.5F, 3.8F);
    public static final RegistryObject<EntityType<ApocalypseBossEntity>> PRIMORDIAL_DEMON = regBoss("primordial_demon", 1.9F, 4.8F);
    public static final RegistryObject<EntityType<ApocalypseBossEntity>> WORLD_DEVOURER = regBoss("world_devourer", 2.1F, 5.0F);
    public static final RegistryObject<EntityType<ApocalypseBossEntity>> VOID_ENTITY = regBoss("void_entity", 1.4F, 3.7F);
    public static final RegistryObject<EntityType<ApocalypseBossEntity>> APOCALYPSE_HERALD = regBoss("apocalypse_herald", 1.4F, 3.6F);

    // 4 NPCs
    public static final RegistryObject<EntityType<ApocalypseNpcEntity>> SURVIVOR_NPC = regNpc("survivor_npc", MobCategory.CREATURE);
    public static final RegistryObject<EntityType<ApocalypseNpcEntity>> DEMON_HUNTER_NPC = regNpc("demon_hunter_npc", MobCategory.CREATURE);
    public static final RegistryObject<EntityType<ApocalypseNpcEntity>> PRIEST_NPC = regNpc("priest_npc", MobCategory.CREATURE);
    public static final RegistryObject<EntityType<ApocalypseNpcEntity>> CULTIST_NPC = regNpc("cultist_npc", MobCategory.MONSTER);

    private static RegistryObject<EntityType<DemonEntity>> regDemon(String id, float w, float h, boolean fireImm) {
        return ENTITIES.register(id, () -> {
            var b = EntityType.Builder.of(DemonEntity::new, MobCategory.MONSTER).sized(w, h);
            if (fireImm) b.fireImmune();
            return b.build(id);
        });
    }

    private static RegistryObject<EntityType<AngelEntity>> regAngel(String id, MobCategory cat, float w, float h) {
        return ENTITIES.register(id, () -> EntityType.Builder.of(AngelEntity::new, cat).sized(w, h).build(id));
    }

    private static RegistryObject<EntityType<ApocalypseBossEntity>> regBoss(String id, float w, float h) {
        return ENTITIES.register(id, () -> EntityType.Builder.of(ApocalypseBossEntity::new, MobCategory.MONSTER).sized(w, h).fireImmune().build(id));
    }

    private static RegistryObject<EntityType<ApocalypseNpcEntity>> regNpc(String id, MobCategory cat) {
        return ENTITIES.register(id, () -> EntityType.Builder.of(ApocalypseNpcEntity::new, cat).sized(0.6F, 1.95F).build(id));
    }

    public static void registerAttributes(EntityAttributeCreationEvent e) {
        e.put(LESSER_DEMON.get(), DemonEntity.createAttributes(40, 7, 0.31, 4).build());
        e.put(GIANT_DEMON.get(), DemonEntity.createAttributes(145, 15, 0.25, 10).build());
        e.put(FLYING_DEMON.get(), DemonEntity.createAttributes(52, 8, 0.35, 5).build());
        e.put(FIRE_DEMON.get(), DemonEntity.createAttributes(60, 9, 0.32, 6).build());
        e.put(SHADOW_DEMON.get(), DemonEntity.createAttributes(48, 9, 0.35, 5).build());
        e.put(INVISIBLE_DEMON.get(), DemonEntity.createAttributes(44, 10, 0.36, 4).build());
        e.put(DEMON_GENERAL.get(), DemonEntity.createAttributes(185, 14, 0.30, 12).build());
        e.put(HELL_PRINCE.get(), DemonEntity.createAttributes(250, 17, 0.33, 14).build());

        e.put(COMMON_ANGEL.get(), AngelEntity.createAttributes(48, 6, 0.30, 5).build());
        e.put(WARRIOR_ANGEL.get(), AngelEntity.createAttributes(75, 10, 0.32, 8).build());
        e.put(ARCHANGEL.get(), AngelEntity.createAttributes(150, 14, 0.34, 12).build());
        e.put(SERAPHIM.get(), AngelEntity.createAttributes(180, 15, 0.35, 13).build());
        e.put(CHERUB.get(), AngelEntity.createAttributes(45, 7, 0.38, 6).build());
        e.put(GUARDIAN_ANGEL.get(), AngelEntity.createAttributes(110, 9, 0.30, 14).build());
        e.put(FALLEN_ANGEL.get(), AngelEntity.createAttributes(90, 12, 0.34, 9).build());
        e.put(CORRUPTED_ANGEL.get(), AngelEntity.createAttributes(110, 13, 0.35, 10).build());

        e.put(WAR_HORSEMAN.get(), ApocalypseBossEntity.createAttributes(340, 18, 0.37, 14).build());
        e.put(PESTILENCE_HORSEMAN.get(), ApocalypseBossEntity.createAttributes(320, 16, 0.36, 12).build());
        e.put(FAMINE_HORSEMAN.get(), ApocalypseBossEntity.createAttributes(330, 17, 0.36, 12).build());
        e.put(DEATH_HORSEMAN.get(), ApocalypseBossEntity.createAttributes(390, 21, 0.38, 15).build());
        e.put(HELL_KING.get(), ApocalypseBossEntity.createAttributes(600, 24, 0.35, 18).build());
        e.put(CELESTIAL_EMPEROR.get(), ApocalypseBossEntity.createAttributes(620, 24, 0.36, 18).build());
        e.put(SUPREME_FALLEN_ANGEL.get(), ApocalypseBossEntity.createAttributes(540, 22, 0.37, 16).build());
        e.put(PRIMORDIAL_DEMON.get(), ApocalypseBossEntity.createAttributes(680, 26, 0.31, 20).build());
        e.put(WORLD_DEVOURER.get(), ApocalypseBossEntity.createAttributes(750, 27, 0.32, 20).build());
        e.put(VOID_ENTITY.get(), ApocalypseBossEntity.createAttributes(580, 23, 0.38, 16).build());
        e.put(APOCALYPSE_HERALD.get(), ApocalypseBossEntity.createAttributes(520, 21, 0.36, 15).build());

        e.put(SURVIVOR_NPC.get(), ApocalypseNpcEntity.createAttributes(55, 8, 0.30, 5).build());
        e.put(DEMON_HUNTER_NPC.get(), ApocalypseNpcEntity.createAttributes(85, 12, 0.33, 9).build());
        e.put(PRIEST_NPC.get(), ApocalypseNpcEntity.createAttributes(50, 5, 0.28, 4).build());
        e.put(CULTIST_NPC.get(), ApocalypseNpcEntity.createAttributes(46, 8, 0.30, 4).build());
    }

    public static void registerSpawnPlacements(SpawnPlacementRegisterEvent e) {
        e.register(LESSER_DEMON.get(), SpawnPlacements.Type.ON_GROUND, Heightmap.Types.MOTION_BLOCKING_NO_LEAVES, Monster::checkMonsterSpawnRules, SpawnPlacementRegisterEvent.Operation.REPLACE);
        e.register(SHADOW_DEMON.get(), SpawnPlacements.Type.ON_GROUND, Heightmap.Types.MOTION_BLOCKING_NO_LEAVES, Monster::checkMonsterSpawnRules, SpawnPlacementRegisterEvent.Operation.REPLACE);
        e.register(INVISIBLE_DEMON.get(), SpawnPlacements.Type.ON_GROUND, Heightmap.Types.MOTION_BLOCKING_NO_LEAVES, Monster::checkMonsterSpawnRules, SpawnPlacementRegisterEvent.Operation.REPLACE);
        e.register(GIANT_DEMON.get(), SpawnPlacements.Type.ON_GROUND, Heightmap.Types.MOTION_BLOCKING_NO_LEAVES, Monster::checkAnyLightMonsterSpawnRules, SpawnPlacementRegisterEvent.Operation.REPLACE);
        e.register(FLYING_DEMON.get(), SpawnPlacements.Type.ON_GROUND, Heightmap.Types.MOTION_BLOCKING_NO_LEAVES, Monster::checkAnyLightMonsterSpawnRules, SpawnPlacementRegisterEvent.Operation.REPLACE);
        e.register(FIRE_DEMON.get(), SpawnPlacements.Type.ON_GROUND, Heightmap.Types.MOTION_BLOCKING_NO_LEAVES, Monster::checkAnyLightMonsterSpawnRules, SpawnPlacementRegisterEvent.Operation.REPLACE);
        e.register(DEMON_GENERAL.get(), SpawnPlacements.Type.ON_GROUND, Heightmap.Types.MOTION_BLOCKING_NO_LEAVES, Monster::checkAnyLightMonsterSpawnRules, SpawnPlacementRegisterEvent.Operation.REPLACE);
        e.register(HELL_PRINCE.get(), SpawnPlacements.Type.ON_GROUND, Heightmap.Types.MOTION_BLOCKING_NO_LEAVES, Monster::checkAnyLightMonsterSpawnRules, SpawnPlacementRegisterEvent.Operation.REPLACE);
        e.register(FALLEN_ANGEL.get(), SpawnPlacements.Type.ON_GROUND, Heightmap.Types.MOTION_BLOCKING_NO_LEAVES, net.minecraft.world.entity.Mob::checkMobSpawnRules, SpawnPlacementRegisterEvent.Operation.REPLACE);
        e.register(CORRUPTED_ANGEL.get(), SpawnPlacements.Type.ON_GROUND, Heightmap.Types.MOTION_BLOCKING_NO_LEAVES, net.minecraft.world.entity.Mob::checkMobSpawnRules, SpawnPlacementRegisterEvent.Operation.REPLACE);
        e.register(CULTIST_NPC.get(), SpawnPlacements.Type.ON_GROUND, Heightmap.Types.MOTION_BLOCKING_NO_LEAVES, net.minecraft.world.entity.Mob::checkMobSpawnRules, SpawnPlacementRegisterEvent.Operation.REPLACE);    }
}
""")

print("mod_2_entidades.py concluido com sucesso! (31 entidades)")
