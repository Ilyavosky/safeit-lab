from lab.profile import Profile
from lab.profiles import pedidos, socios, tienda

REGISTRY: dict[str, Profile] = {
    tienda.PROFILE.name: tienda.PROFILE,
    pedidos.PROFILE.name: pedidos.PROFILE,
    socios.PROFILE.name: socios.PROFILE,
}
