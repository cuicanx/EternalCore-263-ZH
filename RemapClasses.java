import org.objectweb.asm9.ClassReader;
import org.objectweb.asm9.ClassWriter;
import org.objectweb.asm9.commons.ClassRemapper;
import org.objectweb.asm9.commons.Remapper;

import java.io.IOException;
import java.nio.charset.StandardCharsets;
import java.nio.file.Files;
import java.nio.file.Path;
import java.nio.file.Paths;
import java.util.HashMap;
import java.util.Map;
import java.util.stream.Stream;

/** 按 mapping 文件（每行 oldInternalName=newInternalName）批量重映射目录下的 class。 */
public final class RemapClasses {
    public static void main(String[] args) throws Exception {
        if (args.length != 3) {
            System.err.println("usage: java RemapClasses <src-dir> <out-dir> <mapping.txt>");
            System.exit(2);
        }
        Path src = Paths.get(args[0]), out = Paths.get(args[1]);
        Map<String, String> map = new HashMap<>();
        for (String line : Files.readAllLines(Paths.get(args[2]), StandardCharsets.UTF_8)) {
            line = line.trim();
            if (line.isEmpty() || line.startsWith("#")) continue;
            int i = line.indexOf('=');
            if (i > 0) map.put(line.substring(0, i), line.substring(i + 1));
        }
        Remapper remapper = new Remapper() {
            @Override
            public String map(String internalName) {
                return map.getOrDefault(internalName, internalName);
            }
        };
        int count = 0;
        try (Stream<Path> paths = Files.walk(src)) {
            for (Path p : paths.filter(p -> p.toString().endsWith(".class")).toList()) {
                String rel = src.relativize(p).toString().replace('\\', '/');
                String internal = rel.substring(0, rel.length() - 6);
                String mapped = remapper.map(internal);
                byte[] bytes = Files.readAllBytes(p);
                ClassReader reader = new ClassReader(bytes);
                ClassWriter writer = new ClassWriter(0);
                reader.accept(new ClassRemapper(writer, remapper), 0);
                Path target = out.resolve(mapped + ".class");
                Files.createDirectories(target.getParent());
                Files.write(target, writer.toByteArray());
                count++;
            }
        }
        System.out.println("remapped " + count + " classes -> " + out);
    }
}
