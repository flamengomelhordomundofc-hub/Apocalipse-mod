import os

def write_file(path, content):
    os.makedirs(os.path.dirname(path) or ".", exist_ok=True)
    with open(path, "w", encoding="utf-8", newline="\n") as f:
        f.write(content.lstrip("\n"))

write_file("settings.gradle", """
pluginManagement {
    repositories {
        gradlePluginPortal()
        maven {
            name = 'MinecraftForge'
            url = 'https://maven.minecraftforge.net/'
        }
    }
}
plugins {
    id 'org.gradle.toolchains.foojay-resolver-convention' version '0.7.0'
}
rootProject.name = 'apocalipse'
""")

write_file("gradle.properties", """
org.gradle.jvmargs=-Xmx3G
org.gradle.daemon=false
""")

write_file("build.gradle", """
plugins {
    id 'java'
    id 'net.minecraftforge.gradle' version '[6.0.24,6.2)'
}

version = '1.0.0'
group = 'com.apocalipse'

base {
    archivesName = 'apocalipse-1.20.1'
}

java.toolchain.languageVersion = JavaLanguageVersion.of(17)

minecraft {
    mappings channel: 'official', version: '1.20.1'
    copyIdeResources = true
}

dependencies {
    minecraft 'net.minecraftforge:forge:1.20.1-47.3.0'
}

tasks.named('jar', Jar).configure {
    manifest {
        attributes([
            'Specification-Title'     : 'apocalipse',
            'Specification-Vendor'    : 'ApocalipseTeam',
            'Specification-Version'   : '1',
            'Implementation-Title'    : project.name,
            'Implementation-Version'  : project.jar.archiveVersion,
            'Implementation-Vendor'   : 'ApocalipseTeam',
            'Implementation-Timestamp': new Date().format("yyyy-MM-dd'T'HH:mm:ssZ")
        ])
    }
    finalizedBy 'reobfJar'
}

tasks.withType(JavaCompile).configureEach {
    options.encoding = 'UTF-8'
}
""")

write_file("src/main/resources/pack.mcmeta", """
{
  "pack": {
    "description": "Apocalipse: Os Sete Selos - Recursos Completos",
    "pack_format": 15
  }
}
""")

write_file("src/main/resources/META-INF/mods.toml", """
modLoader="javafml"
loaderVersion="[47,)"
license="MIT"

[[mods]]
modId="apocalipse"
version="1.0.0"
displayName="Apocalipse: Os Sete Selos"
authors="ApocalipseTeam"
description="Mod massivo de Apocalipse Biblico, Celestial e Demoniaco com 31 entidades, 11 chefes, 3 dimensoes, 16 poderes, 10 transformacoes, estruturas e eventos mundiais."

[[dependencies.apocalipse]]
modId="forge"
mandatory=true
versionRange="[47.2.0,)"
ordering="NONE"
side="BOTH"

[[dependencies.apocalipse]]
modId="minecraft"
mandatory=true
versionRange="[1.20.1,1.21)"
ordering="NONE"
side="BOTH"
""")

write_file("src/main/java/com/apocalipse/ApocalipseMod.java", """
package com.apocalipse;

import com.apocalipse.config.ApocalypseConfig;
import com.apocalipse.entity.ModEntities;
import com.apocalipse.event.ApocalypseEventHandler;
import com.apocalipse.network.ModNetwork;
import com.apocalipse.registry.ModBlocks;
import com.apocalipse.registry.ModItems;
import com.apocalipse.registry.ModSounds;
import com.apocalipse.world.ModWorldGen;
import net.minecraftforge.common.MinecraftForge;
import net.minecraftforge.eventbus.api.IEventBus;
import net.minecraftforge.fml.ModLoadingContext;
import net.minecraftforge.fml.common.Mod;
import net.minecraftforge.fml.config.ModConfig;
import net.minecraftforge.fml.event.lifecycle.FMLCommonSetupEvent;
import net.minecraftforge.fml.javafmlmod.FMLJavaModLoadingContext;

@Mod(ApocalipseMod.MOD_ID)
public class ApocalipseMod {
    public static final String MOD_ID = "apocalipse";

    public ApocalipseMod() {
        IEventBus modBus = FMLJavaModLoadingContext.get().getModEventBus();
        ModLoadingContext.get().registerConfig(ModConfig.Type.COMMON, ApocalypseConfig.SPEC);

        ModSounds.SOUNDS.register(modBus);
        ModBlocks.BLOCKS.register(modBus);
        ModItems.ITEMS.register(modBus);
        ModItems.TABS.register(modBus);
        ModEntities.ENTITIES.register(modBus);
        ModWorldGen.FEATURES.register(modBus);

        modBus.addListener(this::commonSetup);
        modBus.addListener(ModEntities::registerAttributes);
        modBus.addListener(ModEntities::registerSpawnPlacements);
        modBus.addListener(ApocalypseEventHandler::registerCapabilities);

        MinecraftForge.EVENT_BUS.register(new ApocalypseEventHandler());
    }

    private void commonSetup(final FMLCommonSetupEvent event) {
        event.enqueueWork(ModNetwork::register);
    }
}
""")

write_file("src/main/java/com/apocalipse/config/ApocalypseConfig.java", """
package com.apocalipse.config;

import net.minecraftforge.common.ForgeConfigSpec;

public class ApocalypseConfig {
    public static final ForgeConfigSpec SPEC;
    public static final ForgeConfigSpec.IntValue AUTO_START_DAY;
    public static final ForgeConfigSpec.IntValue DAYS_PER_STAGE;
    public static final ForgeConfigSpec.IntValue EVENT_FREQUENCY_TICKS;
    public static final ForgeConfigSpec.DoubleValue DIFFICULTY_MULTIPLIER;
    public static final ForgeConfigSpec.DoubleValue SPAWN_INTENSITY;
    public static final ForgeConfigSpec.BooleanValue ENABLE_DIMENSIONS;
    public static final ForgeConfigSpec.BooleanValue ENABLE_STRUCTURES;
    public static final ForgeConfigSpec.BooleanValue ENABLE_BOSS_EVENTS;
    public static final ForgeConfigSpec.DoubleValue ENERGY_REGEN_MULTIPLIER;
    public static final ForgeConfigSpec.DoubleValue POWER_DAMAGE_MULTIPLIER;

    static {
        ForgeConfigSpec.Builder b = new ForgeConfigSpec.Builder();
        b.push("apocalipse");
        AUTO_START_DAY = b.comment("Dia do mundo para iniciar o Apocalipse (0 = manual)").defineInRange("autoStartDay", 3, 0, 1000);
        DAYS_PER_STAGE = b.comment("Dias para romper cada novo Selo (1 a 7)").defineInRange("daysPerStage", 2, 1, 100);
        EVENT_FREQUENCY_TICKS = b.comment("Intervalo medio em ticks entre eventos mundiais").defineInRange("eventFrequencyTicks", 10000, 1200, 120000);
        DIFFICULTY_MULTIPLIER = b.comment("Multiplicador de dificuldade do Apocalipse").defineInRange("difficultyMultiplier", 1.0D, 0.25D, 5.0D);
        SPAWN_INTENSITY = b.comment("Intensidade de surgimento de criaturas em eventos").defineInRange("spawnIntensity", 1.0D, 0.2D, 4.0D);
        ENABLE_DIMENSIONS = b.comment("Habilitar Dimensoes Celestial, Infernal e Apocalipse").define("enableDimensions", true);
        ENABLE_STRUCTURES = b.comment("Habilitar geracao natural de estruturas").define("enableStructures", true);
        ENABLE_BOSS_EVENTS = b.comment("Habilitar aparicao de Cavaleiros em eventos").define("enableBossEvents", true);
        ENERGY_REGEN_MULTIPLIER = b.comment("Multiplicador de regeneracao de Energia Sobrenatural").defineInRange("energyRegenMultiplier", 1.0D, 0.1D, 10.0D);
        POWER_DAMAGE_MULTIPLIER = b.comment("Multiplicador de dano dos poderes").defineInRange("powerDamageMultiplier", 1.0D, 0.2D, 5.0D);
        b.pop();
        SPEC = b.build();
    }
}
""")

write_file("src/main/java/com/apocalipse/registry/ModSounds.java", """
package com.apocalipse.registry;

import com.apocalipse.ApocalipseMod;
import net.minecraft.resources.ResourceLocation;
import net.minecraft.sounds.SoundEvent;
import net.minecraftforge.registries.DeferredRegister;
import net.minecraftforge.registries.ForgeRegistries;
import net.minecraftforge.registries.RegistryObject;

public class ModSounds {
    public static final DeferredRegister<SoundEvent> SOUNDS =
            DeferredRegister.create(ForgeRegistries.SOUND_EVENTS, ApocalipseMod.MOD_ID);

    public static final RegistryObject<SoundEvent> APOCALYPSE_HORN = reg("apocalypse_horn");
    public static final RegistryObject<SoundEvent> BOSS_ROAR = reg("boss_roar");
    public static final RegistryObject<SoundEvent> POWER_CELESTIAL = reg("power_celestial");
    public static final RegistryObject<SoundEvent> POWER_DEMONIC = reg("power_demonic");
    public static final RegistryObject<SoundEvent> EARTHQUAKE_RUMBLE = reg("earthquake_rumble");
    public static final RegistryObject<SoundEvent> TRANSFORMATION_SURGE = reg("transformation_surge");
    public static final RegistryObject<SoundEvent> ANGEL_CHANT = reg("angel_chant");
    public static final RegistryObject<SoundEvent> DEMON_SCREAM = reg("demon_scream");
    public static final RegistryObject<SoundEvent> METEOR_IMPACT = reg("meteor_impact");
    public static final RegistryObject<SoundEvent> PORTAL_OPEN = reg("portal_open");

    private static RegistryObject<SoundEvent> reg(String name) {
        return SOUNDS.register(name, () ->
                SoundEvent.createVariableRangeEvent(new ResourceLocation(ApocalipseMod.MOD_ID, name)));
    }
}
""")

write_file("src/main/java/com/apocalipse/world/ModDimensions.java", """
package com.apocalipse.world;

import com.apocalipse.ApocalipseMod;
import com.apocalipse.config.ApocalypseConfig;
import com.apocalipse.registry.ModBlocks;
import com.apocalipse.registry.ModSounds;
import net.minecraft.ChatFormatting;
import net.minecraft.core.BlockPos;
import net.minecraft.core.particles.ParticleTypes;
import net.minecraft.core.registries.Registries;
import net.minecraft.network.chat.Component;
import net.minecraft.resources.ResourceKey;
import net.minecraft.resources.ResourceLocation;
import net.minecraft.server.level.ServerLevel;
import net.minecraft.server.level.ServerPlayer;
import net.minecraft.sounds.SoundSource;
import net.minecraft.world.level.Level;
import net.minecraft.world.level.block.Blocks;
import net.minecraft.world.level.block.state.BlockState;

public class ModDimensions {
    public static final ResourceKey<Level> CELESTIAL = ResourceKey.create(
            Registries.DIMENSION, new ResourceLocation(ApocalipseMod.MOD_ID, "celestial"));
    public static final ResourceKey<Level> INFERNAL = ResourceKey.create(
            Registries.DIMENSION, new ResourceLocation(ApocalipseMod.MOD_ID, "infernal"));
    public static final ResourceKey<Level> APOCALYPSE = ResourceKey.create(
            Registries.DIMENSION, new ResourceLocation(ApocalipseMod.MOD_ID, "apocalypse"));

    public static boolean teleportPlayer(ServerPlayer player, ResourceKey<Level> targetKey) {
        if (!ApocalypseConfig.ENABLE_DIMENSIONS.get()) {
            player.displayClientMessage(Component.literal("Dimensoes desativadas nas configuracoes.").withStyle(ChatFormatting.RED), true);
            return false;
        }
        ResourceKey<Level> destKey = player.level().dimension().equals(targetKey) ? Level.OVERWORLD : targetKey;
        ServerLevel destLevel = player.server.getLevel(destKey);
        if (destLevel == null) {
            player.displayClientMessage(Component.literal("Dimensao indisponivel neste mundo.").withStyle(ChatFormatting.RED), true);
            return false;
        }

        int x = (int) Math.floor(player.getX());
        int z = (int) Math.floor(player.getZ());
        int y = findSafeY(destLevel, destKey, x, z);

        BlockPos center = new BlockPos(x, y, z);
        BlockState floor = destKey.equals(CELESTIAL) ? ModBlocks.SACRED_STONE.get().defaultBlockState()
                : (destKey.equals(INFERNAL) ? ModBlocks.INFERNAL_STONE.get().defaultBlockState()
                : ModBlocks.APOCALYPSE_BRICK.get().defaultBlockState());

        boolean needPad = destLevel.getBlockState(center).isAir() || !destLevel.getFluidState(center).isEmpty();
        if (needPad || destKey.equals(CELESTIAL) || destKey.equals(INFERNAL)) {
            for (int dx = -2; dx <= 2; dx++) {
                for (int dz = -2; dz <= 2; dz++) {
                    destLevel.setBlockAndUpdate(center.offset(dx, 0, dz), floor);
                    for (int dy = 1; dy <= 3; dy++) {
                        destLevel.setBlockAndUpdate(center.offset(dx, dy, dz), Blocks.AIR.defaultBlockState());
                    }
                }
            }
        } else {
            for (int dy = 1; dy <= 3; dy++) {
                destLevel.setBlockAndUpdate(center.offset(0, dy, 0), Blocks.AIR.defaultBlockState());
            }
        }

        player.getPersistentData().putLong("apoc_portal_cd", destLevel.getGameTime() + 80L);
        player.teleportTo(destLevel, x + 0.5D, y + 1.1D, z + 0.5D, player.getYRot(), player.getXRot());
        destLevel.playSound(null, x, y + 1, z, ModSounds.PORTAL_OPEN.get(), SoundSource.PLAYERS, 1.0F, 1.0F);
        destLevel.sendParticles(ParticleTypes.PORTAL, x + 0.5, y + 1.5, z + 0.5, 50, 0.9, 1.1, 0.9, 0.12);

        String label = destKey.equals(CELESTIAL) ? "Reino Celestial"
                : destKey.equals(INFERNAL) ? "Dimensao Infernal"
                : destKey.equals(APOCALYPSE) ? "Dimensao do Apocalipse" : "Mundo Superior";
        player.displayClientMessage(Component.literal("Voce entrou em: " + label).withStyle(ChatFormatting.GOLD, ChatFormatting.BOLD), false);
        return true;
    }

    private static int findSafeY(ServerLevel level, ResourceKey<Level> key, int x, int z) {
        level.getChunk(x >> 4, z >> 4);
        int top = key.equals(INFERNAL) ? 100 : 180;
        int bot = key.equals(INFERNAL) ? 35 : 52;
        for (int y = top; y >= bot; y--) {
            BlockPos p = new BlockPos(x, y, z);
            if (!level.getBlockState(p).isAir() && level.getFluidState(p).isEmpty() && level.getBlockState(p.above()).isAir() && level.getBlockState(p.above(2)).isAir()) {
                return y;
            }
        }
        return key.equals(CELESTIAL) ? 105 : (key.equals(INFERNAL) ? 68 : 80);
    }
}
""")

write_file("src/main/java/com/apocalipse/world/ApocalypseSavedData.java", """
package com.apocalipse.world;

import com.apocalipse.network.ModNetwork;
import net.minecraft.nbt.CompoundTag;
import net.minecraft.server.MinecraftServer;
import net.minecraft.world.level.saveddata.SavedData;
import net.minecraftforge.network.PacketDistributor;

public class ApocalypseSavedData extends SavedData {
    public boolean active = false;
    public int stage = 0;
    public String currentEvent = "NONE";
    public int eventTicks = 0;
    public long startDay = -1L;
    public int bossesDefeated = 0;
    public int eventCooldown = 5000;

    public static ApocalypseSavedData get(MinecraftServer server) {
        return server.overworld().getDataStorage().computeIfAbsent(
                ApocalypseSavedData::load,
                ApocalypseSavedData::new,
                "apocalipse_world_data"
        );
    }

    public static ApocalypseSavedData load(CompoundTag tag) {
        ApocalypseSavedData d = new ApocalypseSavedData();
        d.active = tag.getBoolean("active");
        d.stage = tag.getInt("stage");
        d.currentEvent = tag.contains("currentEvent") ? tag.getString("currentEvent") : "NONE";
        d.eventTicks = tag.getInt("eventTicks");
        d.startDay = tag.contains("startDay") ? tag.getLong("startDay") : -1L;
        d.bossesDefeated = tag.getInt("bossesDefeated");
        d.eventCooldown = tag.contains("eventCooldown") ? tag.getInt("eventCooldown") : 5000;
        return d;
    }

    @Override
    public CompoundTag save(CompoundTag tag) {
        tag.putBoolean("active", active);
        tag.putInt("stage", stage);
        tag.putString("currentEvent", currentEvent);
        tag.putInt("eventTicks", eventTicks);
        tag.putLong("startDay", startDay);
        tag.putInt("bossesDefeated", bossesDefeated);
        tag.putInt("eventCooldown", eventCooldown);
        return tag;
    }

    public void syncAll(MinecraftServer server) {
        setDirty();
        ModNetwork.CHANNEL.send(PacketDistributor.ALL.noArg(),
                new ModNetwork.SyncWorldPacket(active, stage, currentEvent, eventTicks, bossesDefeated));
    }
}
""")

write_file("src/main/java/com/apocalipse/capability/PlayerApocalypseData.java", """
package com.apocalipse.capability;

import net.minecraft.nbt.CompoundTag;

public class PlayerApocalypseData {
    public float energy = 100.0F;
    public float maxEnergy = 100.0F;
    public int level = 1;
    public int xp = 0;
    public int skillPoints = 2;
    public int unlockedPowersMask = (1 << 0) | (1 << 1) | (1 << 8) | (1 << 9);
    public int celestialRep = 0;
    public int demonicRep = 0;
    public int corruption = 0;
    public int selectedPower = 0;
    public int transformation = 0;
    public int cooldown = 0;
    public int mobsSlain = 0;
    public boolean questActive = false;
    public int questProgress = 0;
    public int questGoal = 5;
    public int questsCompleted = 0;

    public int xpForNextLevel() {
        return 100 + (level - 1) * 70;
    }

    public boolean isPowerUnlocked(int id) {
        return id >= 0 && id < 30 && (unlockedPowersMask & (1 << id)) != 0;
    }

    public void unlockPower(int id) {
        if (id >= 0 && id < 30) unlockedPowersMask |= (1 << id);
    }

    public boolean addXp(int amount) {
        xp += amount;
        boolean leveled = false;
        while (xp >= xpForNextLevel() && level < 50) {
            xp -= xpForNextLevel();
            level++;
            skillPoints++;
            maxEnergy = 100.0F + (level - 1) * 18.0F;
            energy = maxEnergy;
            leveled = true;
        }
        return leveled;
    }

    public void addCorruption(int delta) { corruption = Math.max(0, Math.min(100, corruption + delta)); }
    public void addCelestialRep(int delta) { celestialRep = Math.max(0, Math.min(2000, celestialRep + delta)); }
    public void addDemonicRep(int delta) { demonicRep = Math.max(0, Math.min(2000, demonicRep + delta)); }

    public void copyFrom(PlayerApocalypseData o) {
        this.energy = o.energy; this.maxEnergy = o.maxEnergy; this.level = o.level; this.xp = o.xp;
        this.skillPoints = o.skillPoints; this.unlockedPowersMask = o.unlockedPowersMask;
        this.celestialRep = o.celestialRep; this.demonicRep = o.demonicRep; this.corruption = o.corruption;
        this.selectedPower = o.selectedPower; this.transformation = o.transformation; this.cooldown = o.cooldown;
        this.mobsSlain = o.mobsSlain; this.questActive = o.questActive;
        this.questProgress = o.questProgress; this.questGoal = o.questGoal; this.questsCompleted = o.questsCompleted;
    }

    public CompoundTag saveNBT() {
        CompoundTag t = new CompoundTag();
        t.putFloat("energy", energy); t.putFloat("maxEnergy", maxEnergy);
        t.putInt("level", level); t.putInt("xp", xp);
        t.putInt("skillPoints", skillPoints); t.putInt("unlockedPowersMask", unlockedPowersMask);
        t.putInt("celestialRep", celestialRep); t.putInt("demonicRep", demonicRep);
        t.putInt("corruption", corruption); t.putInt("selectedPower", selectedPower);
        t.putInt("transformation", transformation); t.putInt("cooldown", cooldown);
        t.putInt("mobsSlain", mobsSlain); t.putBoolean("questActive", questActive);
        t.putInt("questProgress", questProgress); t.putInt("questGoal", questGoal);
        t.putInt("questsCompleted", questsCompleted);
        return t;
    }

    public void loadNBT(CompoundTag t) {
        if (t.contains("maxEnergy")) maxEnergy = Math.max(100.0F, t.getFloat("maxEnergy"));
        if (t.contains("energy")) energy = Math.min(maxEnergy, t.getFloat("energy"));
        if (t.contains("level")) level = Math.max(1, t.getInt("level"));
        xp = t.getInt("xp");
        skillPoints = t.contains("skillPoints") ? t.getInt("skillPoints") : 2;
        if (t.contains("unlockedPowersMask")) unlockedPowersMask = t.getInt("unlockedPowersMask");
        celestialRep = t.getInt("celestialRep"); demonicRep = t.getInt("demonicRep");
        corruption = t.getInt("corruption"); selectedPower = t.getInt("selectedPower");
        transformation = t.getInt("transformation"); cooldown = t.getInt("cooldown");
        mobsSlain = t.getInt("mobsSlain"); questActive = t.getBoolean("questActive");
        questProgress = t.getInt("questProgress");
        questGoal = t.contains("questGoal") ? Math.max(3, t.getInt("questGoal")) : 5;
        questsCompleted = t.getInt("questsCompleted");
    }
}
""")

write_file("src/main/java/com/apocalipse/capability/PlayerDataProvider.java", """
package com.apocalipse.capability;

import net.minecraft.core.Direction;
import net.minecraft.nbt.CompoundTag;
import net.minecraftforge.common.capabilities.Capability;
import net.minecraftforge.common.capabilities.CapabilityManager;
import net.minecraftforge.common.capabilities.CapabilityToken;
import net.minecraftforge.common.capabilities.ICapabilitySerializable;
import net.minecraftforge.common.util.LazyOptional;
import org.jetbrains.annotations.NotNull;
import org.jetbrains.annotations.Nullable;

public class PlayerDataProvider implements ICapabilitySerializable<CompoundTag> {
    public static final Capability<PlayerApocalypseData> CAPABILITY =
            CapabilityManager.get(new CapabilityToken<>() {});

    private final PlayerApocalypseData data = new PlayerApocalypseData();
    private final LazyOptional<PlayerApocalypseData> optional = LazyOptional.of(() -> data);

    @Override
    public @NotNull <T> LazyOptional<T> getCapability(@NotNull Capability<T> cap, @Nullable Direction side) {
        return cap == CAPABILITY ? optional.cast() : LazyOptional.empty();
    }

    @Override public CompoundTag serializeNBT() { return data.saveNBT(); }
    @Override public void deserializeNBT(CompoundTag nbt) { data.loadNBT(nbt); }
}
""")

write_file("src/main/java/com/apocalipse/network/ModNetwork.java", """
package com.apocalipse.network;

import com.apocalipse.ApocalipseMod;
import com.apocalipse.capability.PlayerApocalypseData;
import com.apocalipse.capability.PlayerDataProvider;
import com.apocalipse.client.ClientApocalypseState;
import com.apocalipse.power.PowerSystem;
import net.minecraft.network.FriendlyByteBuf;
import net.minecraft.resources.ResourceLocation;
import net.minecraft.server.level.ServerPlayer;
import net.minecraftforge.api.distmarker.Dist;
import net.minecraftforge.fml.DistExecutor;
import net.minecraftforge.network.NetworkDirection;
import net.minecraftforge.network.NetworkEvent;
import net.minecraftforge.network.NetworkRegistry;
import net.minecraftforge.network.PacketDistributor;
import net.minecraftforge.network.simple.SimpleChannel;

import java.util.function.Supplier;

public class ModNetwork {
    private static final String PROTOCOL = "1";
    public static final SimpleChannel CHANNEL = NetworkRegistry.ChannelBuilder
            .named(new ResourceLocation(ApocalipseMod.MOD_ID, "main"))
            .networkProtocolVersion(() -> PROTOCOL)
            .clientAcceptedVersions(PROTOCOL::equals)
            .serverAcceptedVersions(PROTOCOL::equals)
            .simpleChannel();

    private static int id = 0;

    public static void register() {
        CHANNEL.messageBuilder(SyncWorldPacket.class, id++, NetworkDirection.PLAY_TO_CLIENT)
                .encoder(SyncWorldPacket::encode).decoder(SyncWorldPacket::new)
                .consumerMainThread(SyncWorldPacket::handle).add();
        CHANNEL.messageBuilder(SyncPlayerPacket.class, id++, NetworkDirection.PLAY_TO_CLIENT)
                .encoder(SyncPlayerPacket::encode).decoder(SyncPlayerPacket::new)
                .consumerMainThread(SyncPlayerPacket::handle).add();
        CHANNEL.messageBuilder(UsePowerPacket.class, id++, NetworkDirection.PLAY_TO_SERVER)
                .encoder(UsePowerPacket::encode).decoder(UsePowerPacket::new)
                .consumerMainThread(UsePowerPacket::handle).add();
        CHANNEL.messageBuilder(ActionPacket.class, id++, NetworkDirection.PLAY_TO_SERVER)
                .encoder(ActionPacket::encode).decoder(ActionPacket::new)
                .consumerMainThread(ActionPacket::handle).add();
    }

    public static void syncPlayer(ServerPlayer player, PlayerApocalypseData data) {
        CHANNEL.send(PacketDistributor.PLAYER.with(() -> player), new SyncPlayerPacket(data));
    }

    public static class SyncWorldPacket {
        public final boolean active;
        public final int stage, eventTicks, bossesDefeated;
        public final String event;

        public SyncWorldPacket(boolean active, int stage, String event, int eventTicks, int bossesDefeated) {
            this.active = active; this.stage = stage; this.event = event;
            this.eventTicks = eventTicks; this.bossesDefeated = bossesDefeated;
        }
        public SyncWorldPacket(FriendlyByteBuf b) {
            this(b.readBoolean(), b.readInt(), b.readUtf(64), b.readInt(), b.readInt());
        }
        public void encode(FriendlyByteBuf b) {
            b.writeBoolean(active); b.writeInt(stage); b.writeUtf(event, 64);
            b.writeInt(eventTicks); b.writeInt(bossesDefeated);
        }
        public void handle(Supplier<NetworkEvent.Context> ctx) {
            DistExecutor.unsafeRunWhenOn(Dist.CLIENT, () -> () ->
                    ClientApocalypseState.updateWorld(active, stage, event, eventTicks, bossesDefeated));
            ctx.get().setPacketHandled(true);
        }
    }

    public static class SyncPlayerPacket {
        public final float energy, maxEnergy;
        public final int level, xp, skillPoints, unlockedPowersMask;
        public final int celestialRep, demonicRep, corruption, selectedPower, transformation, cooldown, mobsSlain, questsCompleted;
        public final boolean questActive;
        public final int questProgress, questGoal;

        public SyncPlayerPacket(PlayerApocalypseData d) {
            this.energy = d.energy; this.maxEnergy = d.maxEnergy; this.level = d.level; this.xp = d.xp;
            this.skillPoints = d.skillPoints; this.unlockedPowersMask = d.unlockedPowersMask;
            this.celestialRep = d.celestialRep; this.demonicRep = d.demonicRep; this.corruption = d.corruption;
            this.selectedPower = d.selectedPower; this.transformation = d.transformation; this.cooldown = d.cooldown;
            this.mobsSlain = d.mobsSlain; this.questsCompleted = d.questsCompleted;
            this.questActive = d.questActive; this.questProgress = d.questProgress; this.questGoal = d.questGoal;
        }
        public SyncPlayerPacket(FriendlyByteBuf b) {
            energy = b.readFloat(); maxEnergy = b.readFloat(); level = b.readInt(); xp = b.readInt();
            skillPoints = b.readInt(); unlockedPowersMask = b.readInt();
            celestialRep = b.readInt(); demonicRep = b.readInt(); corruption = b.readInt();
            selectedPower = b.readInt(); transformation = b.readInt(); cooldown = b.readInt();
            mobsSlain = b.readInt(); questsCompleted = b.readInt();
            questActive = b.readBoolean(); questProgress = b.readInt(); questGoal = b.readInt();
        }
        public void encode(FriendlyByteBuf b) {
            b.writeFloat(energy); b.writeFloat(maxEnergy); b.writeInt(level); b.writeInt(xp);
            b.writeInt(skillPoints); b.writeInt(unlockedPowersMask);
            b.writeInt(celestialRep); b.writeInt(demonicRep); b.writeInt(corruption);
            b.writeInt(selectedPower); b.writeInt(transformation); b.writeInt(cooldown);
            b.writeInt(mobsSlain); b.writeInt(questsCompleted);
            b.writeBoolean(questActive); b.writeInt(questProgress); b.writeInt(questGoal);
        }
        public void handle(Supplier<NetworkEvent.Context> ctx) {
            DistExecutor.unsafeRunWhenOn(Dist.CLIENT, () -> () -> ClientApocalypseState.updatePlayer(this));
            ctx.get().setPacketHandled(true);
        }
    }

    public static class UsePowerPacket {
        public final int powerId;
        public UsePowerPacket(int powerId) { this.powerId = powerId; }
        public UsePowerPacket(FriendlyByteBuf b) { this(b.readInt()); }
        public void encode(FriendlyByteBuf b) { b.writeInt(powerId); }
        public void handle(Supplier<NetworkEvent.Context> ctx) {
            ServerPlayer sp = ctx.get().getSender();
            if (sp != null) {
                sp.getCapability(PlayerDataProvider.CAPABILITY).ifPresent(d -> {
                    PowerSystem.castPower(sp, d, powerId < 0 ? d.selectedPower : powerId);
                    syncPlayer(sp, d);
                });
            }
            ctx.get().setPacketHandled(true);
        }
    }

    public static class ActionPacket {
        public final int actionType, value;
        public ActionPacket(int actionType, int value) { this.actionType = actionType; this.value = value; }
        public ActionPacket(FriendlyByteBuf b) { this(b.readInt(), b.readInt()); }
        public void encode(FriendlyByteBuf b) { b.writeInt(actionType); b.writeInt(value); }
        public void handle(Supplier<NetworkEvent.Context> ctx) {
            ServerPlayer sp = ctx.get().getSender();
            if (sp != null) {
                sp.getCapability(PlayerDataProvider.CAPABILITY).ifPresent(d -> {
                    switch (actionType) {
                        case 0 -> PowerSystem.selectPower(sp, d, value);
                        case 1 -> PowerSystem.setTransformation(sp, d, value);
                        case 2 -> PowerSystem.toggleQuickTransformation(sp, d);
                        case 3 -> PowerSystem.unlockPowerSkill(sp, d, value);
                    }
                    syncPlayer(sp, d);
                });
            }
            ctx.get().setPacketHandled(true);
        }
    }
}
""")

print("mod_1_base.py concluido com sucesso!")
