import { AppNav } from "./components/AppNav";
import { GalleryPage } from "./components/GalleryPage";
import { Workspace } from "./components/Workspace";
import { usePhotoTutor } from "./hooks/usePhotoTutor";


function App() {
  const tutor = usePhotoTutor();

  return (
    <div className="app-shell">
      <input
        ref={tutor.fileInputRef}
        className="sr-only"
        type="file"
        accept="image/png,image/jpeg,image/webp"
        onChange={tutor.handleFileChange}
      />

      <AppNav activeView={tutor.view} onGalleryClick={() => void tutor.openGallery()} />

      <div className="content-shell">
        {tutor.view === "gallery" ? (
          <GalleryPage
            images={tutor.galleryImages}
            loading={tutor.loadingGallery}
            hasMore={tutor.galleryHasMore}
            onImageClick={tutor.handleSavedImageClick}
            onUploadClick={tutor.startUpload}
            onLoadMore={tutor.loadMoreGallery}
          />
        ) : (
          <Workspace
            previewUrl={tutor.previewUrl}
            ocrResult={tutor.ocrResult}
            searchResult={tutor.searchResult}
            selectedBox={tutor.selectedBox}
            selectedBoxId={tutor.selectedBoxId}
            activeCard={tutor.activeCard}
            loadingImage={tutor.loadingImage}
            loadingBoxId={tutor.loadingBoxId}
            savingUpload={tutor.savingUpload}
            photoFrameStyle={tutor.photoFrameStyle}
            showSearchPanel={tutor.showSearchPanel}
            showRightPanel={tutor.showRightPanel}
            onBoxClick={tutor.handleBoxClick}
            onMatchClick={tutor.handleSavedImageClick}
            onSaveUpload={tutor.handleSaveUpload}
          />
        )}
      </div>

      {tutor.error ? <div className="error-bar">{tutor.error}</div> : null}
    </div>
  );
}


export default App;
