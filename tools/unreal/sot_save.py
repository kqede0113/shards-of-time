# 刻のカケラ: エディタの Python から保存するときの手伝い
#   .gitattributes で .uasset / .umap は lockable なので、git-lfs がチェックアウトのときに読み取り専用にする。
#   そのまま保存すると「LogSavePackage: Error: Cannot remove ... as it is read only!」で保存されず、
#   エディタを閉じると直したものが消える（Python には失敗が返らない）。
#   ここの関数は、保存の前にファイルを書き込めるようにしてから保存し、保存できたかを確かめる。
#
# 使い方（tools/unreal のスクリプトから）:
#   sys.path.insert(0, HERE); import sot_save
#   sot_save.save_asset(bp)          # 1 つ
#   sot_save.save_dirty()            # 汚れたもの全部（レベルに置いたアクタも）
# アクタの位置などを Python で変えたときは、先に actor.modify() を呼ぶ（呼ばないと汚れた扱いにならず、保存されない）
import os
import stat

import unreal


def file_of(pkg_name):
    """/Game/... のパッケージ名から、ディスク上のファイルを返す（なければ None）"""
    proj = unreal.Paths.convert_relative_path_to_full(unreal.Paths.project_dir())
    rel = pkg_name.split(".")[0].replace("/Game/", "Content/", 1)
    for ext in (".uasset", ".umap"):
        f = os.path.join(proj, rel + ext)
        if os.path.exists(f):
            return f
    return None


def make_writable(pkg_name):
    f = file_of(pkg_name)
    if f and not os.access(f, os.W_OK):
        os.chmod(f, stat.S_IWRITE | stat.S_IREAD)
        return True
    return False


def _dirty():
    return list(unreal.EditorLoadingAndSavingUtils.get_dirty_content_packages()) + \
        list(unreal.EditorLoadingAndSavingUtils.get_dirty_map_packages())


def save_asset(asset):
    """アセットを 1 つ保存する。保存できなければ例外"""
    pkg = asset.get_outermost().get_name()
    make_writable(pkg)
    unreal.EditorAssetLibrary.save_loaded_asset(asset, False)
    if pkg in [p.get_name() for p in _dirty()]:
        raise RuntimeError("保存できなかった: %s（Saved/Logs の LogSavePackage を見る）" % pkg)
    return pkg


def save_dirty():
    """汚れたパッケージを全部保存する。保存したものの名前の一覧を返す。残ったら例外"""
    pk = _dirty()
    for p in pk:
        make_writable(p.get_name())
    if pk:
        unreal.EditorLoadingAndSavingUtils.save_packages(pk, True)
    left = [p.get_name() for p in _dirty()]
    if left:
        raise RuntimeError("保存できなかった: %s" % left)
    return [p.get_name() for p in pk]
